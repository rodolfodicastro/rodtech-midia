#!/usr/bin/env python3
"""Robô de publicação do Instagram (@rodtech.ti e @appgymflow).

Lê um posts.json, publica pela Graph API oficial da Meta os posts cuja hora já
chegou e marca cada um como publicado. Sem dependências externas.

Tipos de post (campo "tipo"):
  feed  (padrão) "imagens": 1 imagem = post único, 2 a 10 = carrossel
  reels "video": caminho do .mp4 no repositório; "capa" (opcional) imagem de capa;
        "musica": {"buscas": ["treino", ...]} tenta anexar uma música em alta do
        catálogo do Instagram (API de áudio). Sem música encontrada, sai sem música.
  story "imagens": [1 imagem 1080x1920] ou "video": .mp4

Variáveis de ambiente:
  IG_USER_ID        id da conta do Instagram Business (ex.: 17841456073441533)
  IG_ACCESS_TOKEN   token de acesso (Secret do GitHub; nunca no código)
  GRAPH_API_VERSION versão da Graph API (padrão v25.0)
  MODO_TESTE        "1" valida token e imagens sem publicar nada
  IMAGENS_BASE_URL  URL base das imagens (padrão: raw do próprio repositório)
  POSTS_JSON        caminho do posts.json (padrão: posts.json na raiz)
  CONTA_OPCIONAL    "1" = sem token configurado não é erro (conta ainda em implantação)
  FB_PAGE_ID        id da página do Facebook: publica lá também (ver robo/facebook.py)
"""
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POSTS_JSON = os.environ.get("POSTS_JSON", os.path.join(RAIZ, "posts.json"))
GRAPH = os.environ.get("GRAPH_BASE", "https://graph.facebook.com")
VERSAO = os.environ.get("GRAPH_API_VERSION", "v25.0")
TOKEN = os.environ.get("IG_ACCESS_TOKEN", "").strip()
IG_USER = os.environ.get("IG_USER_ID", "").strip()
MODO_TESTE = os.environ.get("MODO_TESTE", "0") == "1"
CONTA_OPCIONAL = os.environ.get("CONTA_OPCIONAL", "0") == "1"
REPO = os.environ.get("GITHUB_REPOSITORY", "rodolfodicastro/rodtech-midia")
BASE_IMG = os.environ.get(
    "IMAGENS_BASE_URL", f"https://raw.githubusercontent.com/{REPO}/main/"
)
# Post com mais atraso que isso não é publicado sozinho (evita post de Natal em janeiro).
ATRASO_MAXIMO = timedelta(hours=int(os.environ.get("ATRASO_MAXIMO_HORAS", "24")))
FB_PAGE_ID = os.environ.get("FB_PAGE_ID", "").strip()


def log(msg):
    print(msg, flush=True)


def api(metodo, caminho, params=None):
    params = dict(params or {})
    params["access_token"] = TOKEN
    url = f"{GRAPH}/{VERSAO}/{caminho}"
    dados = urllib.parse.urlencode(params).encode()
    if metodo == "GET":
        req = urllib.request.Request(f"{url}?{dados.decode()}")
    else:
        req = urllib.request.Request(url, data=dados, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        corpo = e.read().decode(errors="replace")
        try:
            erro = json.loads(corpo).get("error", {})
            msg = erro.get("error_user_msg") or erro.get("message") or corpo
        except ValueError:
            msg = corpo
        raise RuntimeError(f"Graph API {e.code} em {caminho}: {msg}") from None


def esperar_container(cid, limite=600):
    """Espera o Instagram terminar de processar a mídia."""
    fim = time.time() + limite
    while time.time() < fim:
        st = api("GET", cid, {"fields": "status_code,status"})
        code = st.get("status_code")
        if code == "FINISHED":
            return
        if code in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Instagram recusou a mídia {cid}: {st.get('status')}")
        time.sleep(3)
    raise RuntimeError(f"Tempo esgotado processando a mídia {cid}")


PASSAGEIROS = ("encontrar a mídia", "not found", "could not be found", "unexpected error", "please retry",
               "tente novamente", "try again", "temporarily", "timed out", "timeout", "processingfailed",
               "graph api 500", "graph api 502", "graph api 503", "connection", "2207027", "2207001")
MAX_TENTATIVAS = 3
CONTA = os.path.basename(os.path.dirname(os.path.abspath(POSTS_JSON))) or "conta"
NOMES = {"lucra": "Lucra", "gymflow": "GymFlow", "rodtech": "Rodtech"}
AVISOS = os.environ.get("AVISOS_ARQUIVO", "/tmp/avisos_robo.jsonl")


def erro_passageiro(msg):
    m = msg.lower()
    return any(p in m for p in PASSAGEIROS)


def anotar_aviso(**dados):
    """Guarda o que aconteceu para o passo "Avisos" do workflow mandar um aviso claro no celular."""
    dados["conta"] = NOMES.get(CONTA, CONTA)
    try:
        with open(AVISOS, "a", encoding="utf-8") as f:
            f.write(json.dumps(dados, ensure_ascii=False) + "\n")
    except OSError:
        pass


def url_imagem(nome):
    return nome if nome.startswith("http") else BASE_IMG + urllib.parse.quote(nome)


def checar_imagem(url):
    req = urllib.request.Request(url, method="HEAD")
    with urllib.request.urlopen(req, timeout=30) as r:
        tipo = r.headers.get("Content-Type", "")
        if r.status != 200 or "jpeg" not in tipo:
            raise RuntimeError(f"Imagem inválida ({r.status}, {tipo}): {url}")


def caminho_local(nome):
    return os.path.join(RAIZ, nome)


def enviar_video(params, tentativas=3):
    """Cria o container de vídeo e envia o arquivo direto para a Meta (upload resumível).
    A Meta às vezes recusa o envio com "ProcessingFailedError" e aceita o mesmo arquivo minutos depois
    (aconteceu em 17/12/2026): por isso tenta de novo, 45 s depois, com um container novo, antes de desistir."""
    arquivo = caminho_local(params.pop("_arquivo"))
    params = dict(params, upload_type="resumable")
    with open(arquivo, "rb") as f:
        corpo = f.read()
    for n in range(1, tentativas + 1):
        c = api("POST", f"{IG_USER}/media", params)
        req = urllib.request.Request(
            c.get("uri") or f"https://rupload.facebook.com/ig-api-upload/{VERSAO}/{c['id']}",
            data=corpo,
            method="POST",
            headers={"Authorization": f"OAuth {TOKEN}", "offset": "0", "file_size": str(len(corpo))},
        )
        try:
            with urllib.request.urlopen(req, timeout=300) as r:
                r.read()
            break
        except urllib.error.HTTPError as e:
            msg = f"Falha no envio do vídeo: {e.code} {e.read().decode(errors='replace')}"
            if n == tentativas or e.code in (401, 403):
                raise RuntimeError(msg) from None
            print(f"  envio do vídeo recusado (tentativa {n} de {tentativas}); tentando de novo em 45 s")
            time.sleep(45)
    esperar_container(c["id"])
    return c["id"]


def buscar_musica(buscas, duracao_s, semente=""):
    """Procura uma música do catálogo liberado pela Meta. Sem busca = em alta."""
    minimo = int(duracao_s * 1000)
    for q in list(buscas or []) + [None]:
        params = {"audio_type": "music", "user_id": IG_USER}
        if q:
            params["search_query"] = q
        try:
            res = api("GET", "ig_audio", params)
        except Exception as e:  # noqa: BLE001
            log(f"  música: busca '{q or 'em alta'}' falhou: {e}")
            continue
        itens = res.get("audio") or res.get("data") or (res if isinstance(res, list) else [])
        boas = [it for it in itens
                if (it.get("audio_id") or it.get("id"))
                and int(it.get("duration_in_ms") or 0) in range(0, 10**9)
                and (int(it.get("duration_in_ms") or 0) == 0 or int(it.get("duration_in_ms")) >= minimo)][:5]
        if boas:
            # Varia a escolha entre as 5 primeiras para os Reels não repetirem a mesma faixa.
            it = boas[sum(map(ord, semente)) % len(boas)]
            log(f"  música: {it.get('title')} {it.get('display_artist', '')} (busca: {q or 'em alta'})")
            return str(it.get("audio_id") or it.get("id"))
    return None


def publicar(post):
    tipo = post.get("tipo", "feed")
    legenda = post.get("legenda", "")
    if tipo == "reels":
        params = {"media_type": "REELS", "caption": legenda, "share_to_feed": "true",
                  "_arquivo": post["video"]}
        if post.get("capa"):
            params["cover_url"] = url_imagem(post["capa"])
        musica = post.get("musica")
        aid = buscar_musica(musica.get("buscas"), post.get("duracao_s", 15), post["id"]) if musica else None
        if aid:
            conf = {"audio_id": aid, "audio_volume": musica.get("volume", 80), "video_volume": 1}
            try:
                criacao = enviar_video(dict(params, audio_configuration=json.dumps(conf)))
                post["musica_usada"] = aid
            except Exception as e:  # noqa: BLE001
                log(f"  música recusada ({e}); publicando sem música")
                criacao = enviar_video(params)
        else:
            criacao = enviar_video(params)
    elif tipo == "story":
        if post.get("video"):
            criacao = enviar_video({"media_type": "STORIES", "_arquivo": post["video"]})
        else:
            c = api("POST", f"{IG_USER}/media",
                    {"media_type": "STORIES", "image_url": url_imagem(post["imagens"][0])})
            esperar_container(c["id"])
            criacao = c["id"]
    else:
        imagens = [url_imagem(n) for n in post["imagens"]]
        if len(imagens) == 1:
            c = api("POST", f"{IG_USER}/media", {"image_url": imagens[0], "caption": legenda})
            esperar_container(c["id"])
            criacao = c["id"]
        else:
            if not 2 <= len(imagens) <= 10:
                raise RuntimeError("Carrossel precisa de 2 a 10 imagens")
            filhos = []
            for u in imagens:
                c = api("POST", f"{IG_USER}/media", {"image_url": u, "is_carousel_item": "true"})
                filhos.append(c["id"])
            for f in filhos:
                esperar_container(f)
            c = api(
                "POST",
                f"{IG_USER}/media",
                {"media_type": "CAROUSEL", "children": ",".join(filhos), "caption": legenda},
            )
            esperar_container(c["id"])
            criacao = c["id"]
    # A Meta às vezes responde "não foi possível encontrar a mídia" logo após o container ficar pronto:
    # espera e tenta de novo antes de desistir.
    for tentativa in range(1, 4):
        try:
            pub = api("POST", f"{IG_USER}/media_publish", {"creation_id": criacao})
            return pub["id"]
        except RuntimeError as e:
            if tentativa == 3 or not erro_passageiro(str(e)):
                raise
            log(f"  publicação recusada ({e}); nova tentativa em 30 s")
            time.sleep(30)


def buscar_link(media_id):
    """Link público do post no Instagram (para o calendário do site). Nunca derruba a publicação."""
    try:
        return api("GET", str(media_id), {"fields": "permalink"}).get("permalink")
    except Exception as e:  # noqa: BLE001
        log(f"  sem link para {media_id}: {e}")
        return None


def conferir(p):
    """Modo teste: confere se as mídias do post existem."""
    for n in p.get("imagens", []):
        checar_imagem(url_imagem(n))
    if p.get("capa"):
        checar_imagem(url_imagem(p["capa"]))
    if p.get("video") and not os.path.isfile(caminho_local(p["video"])):
        raise RuntimeError(f"Vídeo não encontrado no repositório: {p['video']}")


def salvar(dados):
    with open(POSTS_JSON, "w", encoding="utf-8") as f:
        json.dump(dados, f, ensure_ascii=False, indent=2)
        f.write("\n")


def main():
    with open(POSTS_JSON, encoding="utf-8") as f:
        dados = json.load(f)

    fb = None
    if FB_PAGE_ID:
        from facebook import Facebook
        fb = Facebook(api, FB_PAGE_ID, url_imagem, caminho_local, VERSAO, log)

    if not TOKEN or not IG_USER:
        log("Falta IG_ACCESS_TOKEN ou IG_USER_ID nos Secrets do GitHub. Nada feito.")
        return 1 if MODO_TESTE and not CONTA_OPCIONAL else 0

    agora = datetime.now(timezone.utc)
    pendentes = [p for p in dados["posts"] if p.get("status") == "pendente"]

    if MODO_TESTE:
        conta = api("GET", IG_USER, {"fields": "username"})
        log(f"Token OK. Conta: @{conta.get('username')}")
        for p in pendentes:
            conferir(p)
            log(f"OK  {p['data_hora']}  {p.get('tipo', 'feed'):5}  {p['id']}")
        if any(p.get("musica") for p in pendentes):
            aid = buscar_musica(["treino"], 10)
            log(f"API de áudio: {'OK' if aid else 'sem resultado (Reels sairão sem música)'}")
        if fb:
            log(f"Facebook: {fb.conferir()}")
        log(f"Modo teste: {len(pendentes)} post(s) pendentes conferidos. Nada foi publicado.")
        return 0

    if not dados.get("robo_ativo", False):
        log("robo_ativo = false no posts.json. Nada publicado.")
        return 0

    # Confere o token em toda execução: se vencer, o GitHub marca falha e avisa por e-mail
    # antes do próximo post, em vez de só descobrirmos na hora de publicar.
    try:
        conta = api("GET", IG_USER, {"fields": "username"})
        log(f"Token OK. Conta: @{conta.get('username')}")
    except Exception as e:  # noqa: BLE001
        log(f"TOKEN COM PROBLEMA, nada publicado: {e}")
        anotar_aviso(evento="token", erro=str(e)[:160])
        return 1

    # Completa o link dos posts já publicados que ainda não têm (poucos por execução).
    sem_link = [p for p in dados["posts"] if p.get("status") == "publicado" and p.get("media_id") and "link" not in p]
    for p in sem_link[:15]:
        p["link"] = buscar_link(p["media_id"]) or ""  # "" = já tentou (ex.: story expirado)
    if sem_link:
        salvar(dados)

    if fb:
        fb.retentar(dados["posts"], lambda: salvar(dados))

    falhas = 0
    for p in pendentes:
        quando = datetime.fromisoformat(p["data_hora"])
        if quando > agora:
            continue
        if agora - quando > ATRASO_MAXIMO:
            p["status"] = "atrasado"
            p["erro"] = f"Hora passou há mais de {ATRASO_MAXIMO}; não publicado automaticamente."
            log(f"ATRASADO  {p['id']}")
            anotar_aviso(evento="atrasado", id=p["id"], tipo=p.get("tipo", "feed"), hora=p["data_hora"])
            salvar(dados)
            falhas += 1
            continue
        log(f"Publicando {p['id']} ...")
        try:
            media_id = publicar(p)
        except Exception as e:  # noqa: BLE001
            p["tentativas"] = p.get("tentativas", 0) + 1
            p["erro"] = str(e)
            tenta_de_novo = erro_passageiro(str(e)) and p["tentativas"] < MAX_TENTATIVAS
            if tenta_de_novo:
                p["status"] = "pendente"  # a próxima rodada (15 min) tenta de novo sozinha
                log(f"FALHOU (tentativa {p['tentativas']}), tento de novo na próxima rodada: {p['id']}: {e}")
            else:
                p["status"] = "erro"
                log(f"ERRO  {p['id']}: {e}")
                falhas += 1
            anotar_aviso(evento="falha", id=p["id"], tipo=p.get("tipo", "feed"), hora=p["data_hora"],
                         erro=str(e)[:160], tentativa=p["tentativas"], vai_tentar=tenta_de_novo)
        else:
            if p.get("tentativas"):
                anotar_aviso(evento="resolvido", id=p["id"], tipo=p.get("tipo", "feed"), hora=p["data_hora"],
                             tentativa=p["tentativas"] + 1)
                p.pop("tentativas", None)
            p["status"] = "publicado"
            p["media_id"] = media_id
            p["publicado_em"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
            p.pop("erro", None)
            p["link"] = buscar_link(media_id) or ""
            log(f"PUBLICADO  {p['id']}  media_id={media_id}")
            if fb:
                salvar(dados)  # o Instagram já saiu: grava antes de tentar o Facebook
                fb.tentar(p)
        salvar(dados)
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main())
