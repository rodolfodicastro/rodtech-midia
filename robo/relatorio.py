#!/usr/bin/env python3
"""Coleta as métricas da semana das três contas (Instagram + página do Facebook).

Roda toda segunda pelo GitHub Actions (.github/workflows/relatorio.yml) e grava
relatorios/AAAA-MM-DD.json (data = segunda-feira do relatório). A página do relatório
lê esses arquivos.

A Meta muda e aposenta métricas com frequência, então cada métrica é pedida separada:
se uma falhar, fica null e o resto segue. Os erros ficam em "avisos" no JSON.

Variáveis: IG_ACCESS_TOKEN (Secret), RELATORIO_FIM (opcional, AAAA-MM-DD: último dia
da semana; padrão = ontem no horário de Brasília).
"""
import json
import os
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import publicar  # noqa: E402  (reaproveita api(), token e versão)
from facebook import Facebook  # noqa: E402
import analise  # noqa: E402

BRT = timezone(timedelta(hours=-3))
RAIZ = publicar.RAIZ
CONTAS = [
    {"chave": "rodtech", "nome": "Rodtech", "ig": "17841456073441533", "pagina": "101654386148662", "posts": "posts.json"},
    {"chave": "gymflow", "nome": "GymFlow", "ig": "17841453290848004", "pagina": "1563994593455663", "posts": "gymflow/posts.json"},
    {"chave": "lucra", "nome": "Lucra Studio", "ig": "17841450899685570", "pagina": "1525355367322199", "posts": "lucra/posts.json"},
]
IG_METRICAS = ["reach", "views", "accounts_engaged", "total_interactions", "likes", "comments",
               "shares", "saves", "profile_views", "profile_links_taps", "follows_and_unfollows"]
MIDIA_METRICAS = ["reach", "views", "likes", "comments", "saved", "shares", "total_interactions"]
PAGINA_METRICAS = ["page_post_engagements", "page_daily_follows_unique", "page_daily_unfollows_unique",
                   "page_media_view"]

avisos = []
api = publicar.api


def tenta(rotulo, fn, padrao=None):
    try:
        return fn()
    except Exception as e:  # noqa: BLE001
        avisos.append(f"{rotulo}: {str(e)[:200]}")
        return padrao


MODO = os.environ.get("RELATORIO_MODO", "semana")  # "semana" (fechada) ou "atual" (últimos 7 dias até agora)


def semana():
    if MODO == "atual":
        t1 = datetime.now(BRT)
        t0 = t1 - timedelta(days=7)
        return t0.date(), t1.date(), t0, t1
    fim_txt = os.environ.get("RELATORIO_FIM")
    fim = (datetime.fromisoformat(fim_txt).date() if fim_txt
           else (datetime.now(BRT) - timedelta(days=1)).date())
    ini = fim - timedelta(days=6)
    t0 = datetime(ini.year, ini.month, ini.day, tzinfo=BRT)
    t1 = datetime(fim.year, fim.month, fim.day, tzinfo=BRT) + timedelta(days=1)
    return ini, fim, t0, t1


def ig_conta(c, t0, t1):
    perfil = tenta(f"{c['nome']} perfil", lambda: api(
        "GET", c["ig"], {"fields": "username,followers_count,follows_count,media_count"}), {}) or {}
    tot = {}
    for m in IG_METRICAS:
        def ler(m=m):
            r = api("GET", f"{c['ig']}/insights", {
                "metric": m, "period": "day", "metric_type": "total_value",
                "since": int(t0.timestamp()), "until": int(t1.timestamp())})
            d = (r.get("data") or [{}])[0]
            tv = d.get("total_value") or {}
            if m == "follows_and_unfollows":
                quebra = {}
                for b in tv.get("breakdowns") or []:
                    for res in b.get("results") or []:
                        quebra[(res.get("dimension_values") or ["?"])[0]] = res.get("value")
                return quebra or tv.get("value")
            return tv.get("value")
        tot[m] = tenta(f"{c['nome']} IG {m}", ler)
    # posts do feed/Reels da semana (stories não aparecem aqui)
    midias = []
    lista = tenta(f"{c['nome']} IG mídias", lambda: api("GET", f"{c['ig']}/media", {
        "fields": "id,caption,media_type,media_product_type,permalink,timestamp,like_count,comments_count",
        "limit": 50}), {}) or {}
    for md in lista.get("data", []):
        quando = datetime.fromisoformat(md["timestamp"].replace("+0000", "+00:00"))
        if not (t0 <= quando < t1):
            continue
        ins = {}
        for m in MIDIA_METRICAS:
            def ler(m=m, mid=md["id"]):
                r = api("GET", f"{mid}/insights", {"metric": m})
                return ((r.get("data") or [{}])[0].get("values") or [{}])[0].get("value")
            ins[m] = tenta(f"{c['nome']} mídia {md['id']} {m}", ler)
        midias.append({
            "id": md["id"], "tipo": md.get("media_product_type") or md.get("media_type"),
            "data": quando.astimezone(BRT).isoformat(timespec="minutes"),
            "titulo": (md.get("caption") or "").split("\n")[0][:90],
            "link": md.get("permalink"), "curtidas": md.get("like_count"),
            "comentarios": md.get("comments_count"), **ins})
    midias.sort(key=lambda x: (x.get("reach") or 0), reverse=True)
    return {"usuario": perfil.get("username"), "seguidores": perfil.get("followers_count"),
            "posts_total": perfil.get("media_count"), "semana": tot, "posts": midias}


def fb_pagina(c, t0, t1):
    fb = Facebook(api, c["pagina"], publicar.url_imagem, publicar.caminho_local, publicar.VERSAO, publicar.log)
    info = tenta(f"{c['nome']} página", lambda: fb.chamar(
        "GET", c["pagina"], {"fields": "name,followers_count,fan_count"}), {}) or {}
    met = {}
    for m in PAGINA_METRICAS:
        def ler(m=m):
            r = fb.chamar("GET", f"{c['pagina']}/insights", {
                "metric": m, "period": "day",
                "since": int(t0.timestamp()), "until": int(t1.timestamp())})
            vals = ((r.get("data") or [{}])[0].get("values") or [])
            return sum(v.get("value") or 0 for v in vals if isinstance(v.get("value"), (int, float)))
        met[m] = tenta(f"{c['nome']} FB {m}", ler)
    # posts que o robô levou ao Facebook nesta semana
    posts = []
    for p in json.load(open(os.path.join(RAIZ, c["posts"]), encoding="utf-8"))["posts"]:
        f = p.get("facebook") or {}
        if f.get("status") != "publicado" or not f.get("id"):
            continue
        quando = datetime.fromisoformat(f.get("publicado_em"))
        if not (t0 <= quando < t1) or p.get("tipo") == "story":
            continue
        d = tenta(f"{c['nome']} FB post {f['id']}", lambda fid=f["id"]: fb.chamar("GET", fid, {
            "fields": "reactions.summary(true).limit(0),comments.summary(true).limit(0),shares,permalink_url"}), {}) or {}
        posts.append({"id": p["id"], "tipo": p.get("tipo"), "link": d.get("permalink_url"),
                      "reacoes": ((d.get("reactions") or {}).get("summary") or {}).get("total_count"),
                      "comentarios": ((d.get("comments") or {}).get("summary") or {}).get("total_count"),
                      "compartilhamentos": (d.get("shares") or {}).get("count", 0) if d else None})
    return {"nome": info.get("name"), "seguidores": info.get("followers_count") or info.get("fan_count"),
            "semana": met, "posts": posts}


def robo(c, t0, t1):
    conta = {"feed": 0, "reels": 0, "story": 0, "facebook": 0, "erros": 0}
    for p in json.load(open(os.path.join(RAIZ, c["posts"]), encoding="utf-8"))["posts"]:
        if p.get("status") == "publicado" and p.get("publicado_em"):
            if t0 <= datetime.fromisoformat(p["publicado_em"]) < t1:
                conta[p.get("tipo", "feed")] = conta.get(p.get("tipo", "feed"), 0) + 1
                if (p.get("facebook") or {}).get("status") == "publicado":
                    conta["facebook"] += 1
        elif p.get("status") in ("erro", "atrasado"):
            if t0 <= datetime.fromisoformat(p["data_hora"]) < t1:
                conta["erros"] += 1
    return conta


def main():
    if not publicar.TOKEN:
        print("Falta IG_ACCESS_TOKEN.")
        return 1
    ini, fim, t0, t1 = semana()
    pasta = os.path.join(RAIZ, "relatorios")
    os.makedirs(pasta, exist_ok=True)
    semanais = sorted(f for f in os.listdir(pasta) if f.startswith("20") and f.endswith(".json"))
    limite = fim.isoformat() if MODO == "atual" else (fim + timedelta(days=1)).isoformat()
    anteriores = [f for f in semanais if f[:10] < limite or (MODO == "atual" and f[:10] <= limite)]
    anterior = json.load(open(os.path.join(pasta, anteriores[-1]), encoding="utf-8")) if anteriores else None
    rel = {"tipo": MODO, "semana": {"inicio": ini.isoformat(), "fim": fim.isoformat()},
           "gerado_em": datetime.now(BRT).isoformat(timespec="minutes"), "contas": []}
    for c in CONTAS:
        print(f"Coletando {c['nome']} ...", flush=True)
        item = {"chave": c["chave"], "nome": c["nome"], "instagram": ig_conta(c, t0, t1),
                "facebook": fb_pagina(c, t0, t1), "robo": robo(c, t0, t1)}
        if anterior:
            ant = next((a for a in anterior["contas"] if a["chave"] == c["chave"]), None)
            if ant:
                item["instagram"]["seguidores_antes"] = ant["instagram"].get("seguidores")
                item["facebook"]["seguidores_antes"] = ant["facebook"].get("seguidores")
                item["instagram"]["semana_antes"] = ant["instagram"].get("semana")
        rel["contas"].append(item)
    rel["avisos"] = avisos
    if anterior:
        rel["comparado_com"] = anterior["semana"]
    nome = "atual.json" if MODO == "atual" else f"{(fim + timedelta(days=1)).isoformat()}.json"
    destino = os.path.join(pasta, nome)
    with open(destino, "w", encoding="utf-8") as f:
        json.dump(rel, f, ensure_ascii=False, indent=1)
        f.write("\n")
    # histórico diário de seguidores (um ponto por dia, o último valor do dia), para o gráfico do painel
    hp = os.path.join(pasta, "historico.json")
    hist = json.load(open(hp, encoding="utf-8")) if os.path.exists(hp) else {"dias": {}}
    hoje_brt = (datetime.now(timezone.utc) - timedelta(hours=3)).date().isoformat()
    hist["dias"][hoje_brt] = {c["chave"]: {"ig": c["instagram"].get("seguidores"), "fb": c["facebook"].get("seguidores")}
                              for c in rel["contas"]}
    hist["dias"] = dict(sorted(hist["dias"].items())[-400:])
    with open(hp, "w", encoding="utf-8") as f:
        json.dump(hist, f, ensure_ascii=False, indent=1)
        f.write("\n")
    semanais = sorted(f for f in os.listdir(pasta) if f.startswith("20") and f.endswith(".json"))
    indice = []
    for f in semanais:
        r = json.load(open(os.path.join(pasta, f), encoding="utf-8"))
        indice.append({"arquivo": f, "inicio": r["semana"]["inicio"], "fim": r["semana"]["fim"]})
    with open(os.path.join(pasta, "indice.json"), "w", encoding="utf-8") as f:
        json.dump({"semanas": indice, "atual": os.path.exists(os.path.join(pasta, "atual.json"))}, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print(f"Relatório salvo em {os.path.relpath(destino, RAIZ)} ({len(avisos)} aviso(s))")
    for a in avisos[:40]:
        print("  aviso:", a)
    try:
        analise.analisar(rel, MODO)
    except Exception as e:  # noqa: BLE001 — a análise nunca derruba o relatório
        print("Análise falhou:", e)
    return 0


if __name__ == "__main__":
    sys.exit(main())
