"""Publica na página do Facebook o mesmo post que o robô acabou de publicar no Instagram.

A API do Instagram não compartilha no Facebook, então o robô faz a segunda publicação
pela API de Páginas, com o token da própria página (obtido a partir do token do usuário
do sistema). Precisa da permissão pages_manage_posts no token.

Nunca derruba o robô: qualquer falha fica anotada no post (campo "facebook") e o
Instagram segue normalmente. Posts que falharam são tentados de novo nas próximas
execuções, dentro de uma janela de tempo (stories 6 h, demais 48 h).
"""
import json
import os
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

JANELA = {"story": timedelta(hours=6)}
JANELA_PADRAO = timedelta(hours=48)
MAX_RETENTATIVAS_POR_EXECUCAO = 5


class Facebook:
    def __init__(self, api, page_id, url_imagem, caminho_local, versao, log):
        self.api = api                  # função api(metodo, caminho, params) do robô (token do usuário do sistema)
        self.page_id = page_id
        self.url_imagem = url_imagem
        self.caminho_local = caminho_local
        self.versao = versao
        self.log = log
        self._token = None

    # ---------- token da página ----------
    def token_pagina(self):
        if not self._token:
            r = self.api("GET", self.page_id, {"fields": "access_token,name"})
            if not r.get("access_token"):
                raise RuntimeError("o token não devolveu o token da página (falta acesso à página)")
            self._token = r["access_token"]
        return self._token

    def chamar(self, metodo, caminho, params=None):
        params = dict(params or {})
        params["access_token"] = self.token_pagina()
        url = f"https://graph.facebook.com/{self.versao}/{caminho}"
        dados = urllib.parse.urlencode(params).encode()
        req = (urllib.request.Request(f"{url}?{dados.decode()}") if metodo == "GET"
               else urllib.request.Request(url, data=dados, method="DELETE" if metodo == "DELETE" else "POST"))
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                return json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            corpo = e.read().decode(errors="replace")
            try:
                err = json.loads(corpo).get("error", {})
                msg = err.get("error_user_msg") or err.get("message") or corpo
            except ValueError:
                msg = corpo
            raise RuntimeError(f"Facebook {e.code} em {caminho}: {msg}") from None

    # ---------- conferência (modo teste) ----------
    def conferir(self):
        """Diz se o token consegue publicar na página. Não publica nada."""
        try:
            perms = self.api("GET", "me/permissions", {})
            ok = {p["permission"] for p in perms.get("data", []) if p.get("status") == "granted"}
        except Exception as e:  # noqa: BLE001
            ok = set()
            self.log(f"  Facebook: não consegui ler as permissões ({e})")
        self.log(f"  permissões do token: {', '.join(sorted(ok)) or '(nenhuma lida)'}")
        nome = None
        try:
            nome = self.api("GET", self.page_id, {"fields": "name"}).get("name")
            self.token_pagina()
        except Exception as e:  # noqa: BLE001
            return f"sem acesso à página {self.page_id}: {e}"
        if "pages_manage_posts" not in ok:
            return f"página '{nome}' encontrada, mas o token ainda NÃO tem pages_manage_posts (Facebook vai esperar o token novo)"
        return f"pronto para publicar na página '{nome}'"

    # ---------- publicação ----------
    def publicar(self, post):
        tipo = post.get("tipo", "feed")
        legenda = post.get("legenda", "")
        if tipo == "reels":
            return self._reels(post["video"], legenda)
        if tipo == "story":
            if post.get("video"):
                return self._story_video(post["video"])
            foto = self.chamar("POST", f"{self.page_id}/photos",
                               {"url": self.url_imagem(post["imagens"][0]), "published": "false"})
            r = self.chamar("POST", f"{self.page_id}/photo_stories", {"photo_id": foto["id"]})
            return r.get("post_id") or r.get("id") or foto["id"]
        imagens = [self.url_imagem(n) for n in post["imagens"]]
        if len(imagens) == 1:
            r = self.chamar("POST", f"{self.page_id}/photos", {"url": imagens[0], "message": legenda})
            return r.get("post_id") or r["id"]
        ids = [self.chamar("POST", f"{self.page_id}/photos", {"url": u, "published": "false"})["id"]
               for u in imagens]
        params = {"message": legenda}
        for i, fid in enumerate(ids):
            params[f"attached_media[{i}]"] = json.dumps({"media_fbid": fid})
        return self.chamar("POST", f"{self.page_id}/feed", params)["id"]

    def _enviar_video(self, url_upload, arquivo):
        with open(self.caminho_local(arquivo), "rb") as f:
            corpo = f.read()
        req = urllib.request.Request(url_upload, data=corpo, method="POST", headers={
            "Authorization": f"OAuth {self.token_pagina()}", "offset": "0", "file_size": str(len(corpo))})
        try:
            with urllib.request.urlopen(req, timeout=300) as r:
                r.read()
        except urllib.error.HTTPError as e:
            raise RuntimeError(f"Facebook: falha no envio do vídeo: {e.code} {e.read().decode(errors='replace')}") from None

    def _reels(self, arquivo, legenda):
        ini = self.chamar("POST", f"{self.page_id}/video_reels", {"upload_phase": "start"})
        vid = ini["video_id"]
        self._enviar_video(ini.get("upload_url") or f"https://rupload.facebook.com/video-upload/{self.versao}/{vid}", arquivo)
        fim = self.chamar("POST", f"{self.page_id}/video_reels",
                          {"upload_phase": "finish", "video_id": vid, "video_state": "PUBLISHED",
                           "description": legenda})
        return fim.get("post_id") or vid

    def _story_video(self, arquivo):
        ini = self.chamar("POST", f"{self.page_id}/video_stories", {"upload_phase": "start"})
        vid = ini["video_id"]
        self._enviar_video(ini.get("upload_url") or f"https://rupload.facebook.com/video-upload/{self.versao}/{vid}", arquivo)
        fim = self.chamar("POST", f"{self.page_id}/video_stories", {"upload_phase": "finish", "video_id": vid})
        return fim.get("post_id") or vid

    # ---------- controle por post ----------
    def tentar(self, post):
        """Publica no Facebook e anota o resultado no post. Devolve True se publicou."""
        info = post.get("facebook") or {}
        try:
            fid = self.publicar(post)
        except Exception as e:  # noqa: BLE001
            info.update(status="erro", erro=str(e)[:400], tentativas=info.get("tentativas", 0) + 1)
            post["facebook"] = info
            self.log(f"  Facebook: não publicou ({e})")
            return False
        post["facebook"] = {"status": "publicado", "id": fid,
                            "publicado_em": datetime.now(timezone.utc).isoformat(timespec="seconds")}
        self.log(f"  Facebook: publicado ({fid})")
        return True

    def retentar(self, posts, salvar):
        """Tenta de novo os posts já publicados no Instagram que ainda não foram ao Facebook."""
        agora = datetime.now(timezone.utc)
        feitos = 0
        for p in posts:
            if feitos >= MAX_RETENTATIVAS_POR_EXECUCAO:
                break
            if p.get("status") != "publicado" or (p.get("facebook") or {}).get("status") != "erro":
                continue
            quando = datetime.fromisoformat(p.get("publicado_em") or p["data_hora"])
            if agora - quando > JANELA.get(p.get("tipo", "feed"), JANELA_PADRAO):
                p["facebook"]["status"] = "expirado"
                salvar()
                continue
            self.log(f"Facebook (nova tentativa) {p['id']} ...")
            self.tentar(p)
            feitos += 1
            salvar()
