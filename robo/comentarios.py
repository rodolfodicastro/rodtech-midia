#!/usr/bin/env python3
"""Responde comentários no Instagram e no Facebook das três contas, com modelos aprovados.

Configuração e frases: comentarios/modelos.json.
  "modo": "rascunho"  só anota o que responderia em comentarios/RASCUNHO.md (não publica nada)
  "modo": "ativo"     publica as respostas
  "modo": "desligado" não faz nada

Regras de segurança:
- Responde só elogios, perguntas de preço e pedidos de informação. Reclamação, crítica ou
  pergunta que não se encaixa vai para a lista "Para você responder" e nunca é respondida.
- Nunca responde duas vezes o mesmo comentário, nem comentário que a conta já respondeu,
  nem comentário da própria conta. Só comentários das últimas 72 h, no máximo 10 por execução.
"""
import json
import os
import re
import sys
import unicodedata
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import publicar  # noqa: E402
from facebook import Facebook  # noqa: E402
import mensagens  # noqa: E402
import avisar  # noqa: E402

RAIZ = publicar.RAIZ
PASTA = os.path.join(RAIZ, "comentarios")
BRT = timezone(timedelta(hours=-3))
CONTAS = [
    {"chave": "rodtech", "nome": "Rodtech", "ig": "17841456073441533", "pagina": "101654386148662"},
    {"chave": "gymflow", "nome": "GymFlow", "ig": "17841453290848004", "pagina": "1563994593455663"},
    {"chave": "lucra", "nome": "Lucra Studio", "ig": "17841450899685570", "pagina": "1525355367322199"},
]
api = publicar.api

NEGATIVO = r"nao funciona|nao consigo|golpe|ruim|pessim|reclam|problema|erro|cancel|reembolso|devolv|demor|horrivel|lixo|fraude|enganac|absurd|caro demais|nao gostei|nao recomendo|decepc|denunc|procon"
PRECO = r"preco|valor|quanto|custa|r\$|plano|mensalidade|orcamento|pagar|parcela"
INTERESSE = r"quero|interess|como funciona|como faco|como faz|link|onde|baixar|teste|testar|contratar|me chama|chama no|informac|\binfo\b|saber mais"
ELOGIO = r"amei|top|lindo|perfeit|show|incrivel|parabens|muito bom|massa|demais|sucesso|otimo|excelente|maravilh|sensacional|adorei|arrasou|top demais|que legal|legal"


def normal(txt):
    t = unicodedata.normalize("NFKD", txt or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"\s+", " ", t).strip()


def so_emoji(txt):
    sem = re.sub(r"[\s\W_]+", "", txt or "", flags=re.UNICODE)
    return bool(txt and txt.strip()) and not re.search(r"[A-Za-z0-9À-ÿ]", sem)


def classificar(txt):
    """Devolve (assunto, motivo). assunto: preco, interesse, elogio, humano ou ignorar."""
    if so_emoji(txt):
        return "elogio", "só emojis"
    t = normal(txt)
    sem_mencao = re.sub(r"@[\w.]+", "", t).strip()
    if not sem_mencao:
        return "ignorar", "só marcação de amigos"
    if re.search(NEGATIVO, t):
        return "humano", "parece reclamação ou crítica"
    if re.search(PRECO, t):
        return "preco", "pergunta de preço"
    if re.search(INTERESSE, t):
        return "interesse", "pedido de informação"
    if so_emoji(txt) or (re.search(ELOGIO, t) and len(t) <= 80 and "?" not in t):
        return "elogio", "elogio"
    if "?" in t:
        return "humano", "pergunta que precisa de você"
    return "ignorar", "comentário sem pergunta"


def escolher(frases, cid):
    return frases[sum(map(ord, cid)) % len(frases)]


def carregar(nome, padrao):
    p = os.path.join(PASTA, nome)
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else padrao


def salvar(nome, dados):
    with open(os.path.join(PASTA, nome), "w", encoding="utf-8") as f:
        json.dump(dados, f, ensure_ascii=False, indent=1)
        f.write("\n")


def quando(s):
    return datetime.fromisoformat(s.replace("+0000", "+00:00"))


def comentarios_ig(c, desde):
    eu = api("GET", c["ig"], {"fields": "username"}).get("username")
    midias = api("GET", f"{c['ig']}/media", {"fields": "id,timestamp,comments_count,caption,permalink", "limit": 30}).get("data", [])
    out = []
    for m in midias:
        if not m.get("comments_count") or quando(m["timestamp"]) < desde - timedelta(days=30):
            continue
        res = api("GET", f"{m['id']}/comments", {
            "fields": "id,text,username,timestamp,replies{username}", "limit": 50}).get("data", [])
        for k in res:
            ja = any((r.get("username") or "") == eu for r in (k.get("replies") or {}).get("data", []))
            out.append({"id": k["id"], "rede": "Instagram", "autor": k.get("username") or "",
                        "texto": k.get("text") or "", "quando": k["timestamp"], "proprio": k.get("username") == eu,
                        "ja_respondido": ja, "post": m.get("permalink") or "",
                        "post_titulo": (m.get("caption") or "").split("\n")[0][:60]})
    return out


def comentarios_fb(c, fb, desde):
    posts = fb.chamar("GET", f"{c['pagina']}/feed", {
        "fields": "id,created_time,message,permalink_url,comments.limit(50){id,message,from,created_time,comments.limit(20){from}}",
        "limit": 25}).get("data", [])
    out = []
    for p in posts:
        for k in (p.get("comments") or {}).get("data", []):
            autor = k.get("from") or {}
            ja = any(((r.get("from") or {}).get("id")) == c["pagina"] for r in (k.get("comments") or {}).get("data", []))
            out.append({"id": k["id"], "rede": "Facebook", "autor": autor.get("name") or "alguém",
                        "texto": k.get("message") or "", "quando": k["created_time"],
                        "proprio": autor.get("id") == c["pagina"], "ja_respondido": ja,
                        "post": p.get("permalink_url") or "", "post_titulo": (p.get("message") or "").split("\n")[0][:60]})
    return out


def escrever_rascunho(estado, modo):
    agora = datetime.now(timezone.utc)
    recentes = [v | {"id": k} for k, v in estado.items() if agora - quando(v["quando"]) < timedelta(days=14)]
    recentes.sort(key=lambda v: v["quando"], reverse=True)
    linhas = ["# Comentários: respostas automáticas", "",
              f"Modo atual: **{modo}**. " + ("Nada foi publicado: abaixo está o que o robô responderia."
                                            if modo == "rascunho" else "As respostas abaixo já foram publicadas."),
              "", "Atualizado em " + datetime.now(BRT).strftime("%d/%m/%Y %H:%M") + " (Brasília). Últimos 14 dias.", ""]
    humanos = [v for v in recentes if v["status"] == "humano"]
    linhas += ["## Para você responder", ""]
    if not humanos:
        linhas += ["Nenhum comentário esperando por você.", ""]
    for v in humanos:
        linhas += [f"- **{v['conta']} · {v['rede']}** · {v['autor']}: “{v['texto'][:200]}” ({v['motivo']}) [ver post]({v['post']})"]
    linhas += ["", "## O robô respondeu ou responderia", ""]
    resp = [v for v in recentes if v["status"] in ("proposto", "respondido", "erro")]
    if not resp:
        linhas += ["Nenhum comentário novo para responder.", ""]
    for v in resp:
        marca = {"proposto": "rascunho", "respondido": "publicada", "erro": "falhou"}[v["status"]]
        linhas += [f"- **{v['conta']} · {v['rede']}** · {v['autor']}: “{v['texto'][:200]}”",
                   f"  - Resposta ({marca}): {v['resposta']}"]
    with open(os.path.join(PASTA, "RASCUNHO.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(linhas) + "\n")


def responder_fila(estado):
    """Respostas que você escreveu no painel (rodtech.com.br): o painel grava em
    comentarios/fila_respostas.json e o robô publica na rodada seguinte."""
    fila = carregar("fila_respostas.json", [])
    if not fila:
        return
    sobra = []
    for item in fila:
        c = next((x for x in CONTAS if x["chave"] == item.get("conta")), None)
        cid, texto = item.get("id"), (item.get("texto") or "").strip()
        if not c or not cid or not texto:
            continue
        try:
            if item.get("rede") == "Facebook":
                Facebook(api, c["pagina"], publicar.url_imagem, publicar.caminho_local, publicar.VERSAO, print) \
                    .chamar("POST", f"{cid}/comments", {"message": texto})
            else:
                api("POST", f"{cid}/replies", {"message": texto})
            estado[cid] = {**estado.get(cid, {}), "status": "respondido", "resposta": texto, "por": "você",
                           "respondido_em": datetime.now(timezone.utc).isoformat(timespec="seconds")}
            print(f"Resposta do painel publicada ({c['nome']} {item.get('rede')})")
        except Exception as e:  # noqa: BLE001
            item["tentativas"] = item.get("tentativas", 0) + 1
            item["erro"] = str(e)[:200]
            if item["tentativas"] < 3:
                sobra.append(item)
            else:
                estado[cid] = {**estado.get(cid, {}), "status": "erro", "resposta": texto, "erro": item["erro"]}
            print(f"Resposta do painel falhou: {e}")
    salvar("fila_respostas.json", sobra)
    salvar("estado.json", estado)


def main():
    cfg = carregar("modelos.json", {})
    modo = cfg.get("modo", "rascunho")
    if not publicar.TOKEN:
        print("Falta IG_ACCESS_TOKEN.")
        return 0
    estado = carregar("estado.json", {})
    ja_humanos = {k for k, v in estado.items() if v.get("status") == "humano"}
    responder_fila(estado)
    if modo == "desligado":
        print("Respostas automáticas desligadas.")
        return 0
    agora = datetime.now(timezone.utc)
    limite = agora - timedelta(hours=cfg.get("idade_maxima_horas", 72))
    respondidas = 0
    for c in CONTAS:
        frases = cfg["contas"][c["chave"]]
        fb = Facebook(api, c["pagina"], publicar.url_imagem, publicar.caminho_local, publicar.VERSAO, print)
        lista = []
        for rotulo, fn in (("Instagram", lambda: comentarios_ig(c, agora)), ("Facebook", lambda: comentarios_fb(c, fb, agora))):
            try:
                lista += fn()
            except Exception as e:  # noqa: BLE001
                print(f"{c['nome']} {rotulo}: não consegui ler os comentários ({str(e)[:160]})")
        for k in lista:
            if k["proprio"] or k["id"] in estado and estado[k["id"]]["status"] in ("respondido", "humano", "ignorado", "erro") \
                    and not (estado[k["id"]]["status"] == "ignorado" and mensagens.palavra_chave(c["chave"], k["texto"]) and k["rede"] == "Instagram"):
                continue
            if k["ja_respondido"]:
                estado[k["id"]] = {**{x: k[x] for x in ("rede", "autor", "texto", "quando", "post")},
                                   "conta": c["nome"], "status": "ignorado", "motivo": "a conta já respondeu"}
                continue
            if quando(k["quando"]) < limite and k["id"] not in estado:
                continue
            pc = mensagens.palavra_chave(c["chave"], k["texto"]) if k["rede"] == "Instagram" else None
            if pc:
                if quando(k["quando"]) < agora - timedelta(days=6):
                    continue  # a Meta só deixa responder no direct até 7 dias depois do comentário
                modo_dm = mensagens.config().get("modo", "rascunho")
                st, texto_dm, erro = mensagens.enviar_palavra_chave(c, k["id"], pc, modo_dm)
                publica = escolher(pc["resposta_publica"], k["id"])
                base = {**{x: k[x] for x in ("rede", "autor", "texto", "quando", "post")}, "conta": c["nome"],
                        "assunto": "palavra-chave", "motivo": "pediu pelo comentário", "direct": texto_dm}
                if st == "enviado":
                    try:
                        api("POST", f"{k['id']}/replies", {"message": publica})
                    except Exception as e:  # noqa: BLE001
                        print(f"Direct enviado, mas a resposta pública falhou: {e}")
                    estado[k["id"]] = base | {"status": "respondido", "resposta": publica + " (e mandou o direct)",
                                              "respondido_em": agora.isoformat(timespec="seconds")}
                    print(f"Palavra-chave: direct enviado ({c['nome']})")
                elif st == "erro":
                    estado[k["id"]] = base | {"status": "erro", "resposta": publica, "erro": erro}
                    print(f"Palavra-chave: direct falhou ({c['nome']}): {erro}")
                else:
                    estado[k["id"]] = base | {"status": "proposto", "resposta": publica + " (e mandaria o direct)"}
                continue
            assunto, motivo = classificar(k["texto"])
            base = {**{x: k[x] for x in ("rede", "autor", "texto", "quando", "post")}, "conta": c["nome"],
                    "assunto": assunto, "motivo": motivo}
            if assunto in ("humano", "ignorar"):
                estado[k["id"]] = base | {"status": "humano" if assunto == "humano" else "ignorado"}
                continue
            resposta = estado.get(k["id"], {}).get("resposta") or escolher(frases[assunto], k["id"])
            if modo != "ativo" or quando(k["quando"]) < limite:
                estado[k["id"]] = base | {"status": "proposto", "resposta": resposta}
                continue
            if respondidas >= cfg.get("max_respostas_por_execucao", 10):
                estado[k["id"]] = base | {"status": "proposto", "resposta": resposta}
                continue
            try:
                if k["rede"] == "Instagram":
                    api("POST", f"{k['id']}/replies", {"message": resposta})
                else:
                    fb.chamar("POST", f"{k['id']}/comments", {"message": resposta})
                estado[k["id"]] = base | {"status": "respondido", "resposta": resposta,
                                          "respondido_em": agora.isoformat(timespec="seconds")}
                respondidas += 1
                print(f"Respondido {c['nome']} {k['rede']} ({assunto})")
            except Exception as e:  # noqa: BLE001
                estado[k["id"]] = base | {"status": "erro", "resposta": resposta, "erro": str(e)[:300]}
                print(f"Erro ao responder {c['nome']} {k['rede']}: {e}")
    salvar("estado.json", estado)
    escrever_rascunho(estado, modo)
    novos = [v for k, v in estado.items() if v["status"] == "humano" and k not in ja_humanos]
    if novos:
        v = novos[0]
        avisar.avisar("Comentário para você responder" if len(novos) == 1 else f"{len(novos)} comentários para você",
                      f"{v.get('autor') or 'Alguém'} no {v['conta']}: {(v.get('texto') or '')[:90]}", "/relatorios#comentarios")
    pend = sum(1 for v in estado.values() if v["status"] == "proposto")
    hum = sum(1 for v in estado.values() if v["status"] == "humano")
    print(f"Comentários: modo {modo}, {respondidas} respondido(s) agora, {pend} em rascunho, {hum} para você.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
