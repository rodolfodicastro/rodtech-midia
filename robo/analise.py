#!/usr/bin/env python3
"""Ideias do robô, recalculadas a cada relatório (relatorios/analise.json, lido pelo painel):

- histórico de todos os posts de feed e Reels com os números (relatorios/posts_historico.json);
- melhor horário de cada conta: alcance médio por dia da semana e turno, quando já há posts suficientes;
- campeões para reaproveitar: posts com mais de 3 semanas que mais tiveram salvamentos e compartilhamentos;
- fila de posts: até quando cada conta tem posts agendados;
- avisos no celular: resumo da semana (segunda) e fila acabando (uma vez por dia, de manhã).
"""
import json
import os
from datetime import datetime, timedelta, timezone

import avisar

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BRT = timezone(timedelta(hours=-3))
DIAS = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"]
TURNOS = [("manhã", 0, 12), ("tarde", 12, 18), ("noite", 18, 24)]
ARQ_POSTS = {"rodtech": "posts.json", "gymflow": "gymflow/posts.json", "lucra": "lucra/posts.json"}
MIN_POSTS = 8          # posts com números para sugerir horário
IDADE_CAMPEAO = 21     # dias até um post poder voltar
DIAS_FILA = 7          # avisa quando a fila acaba em menos que isso


def ler(caminho, padrao):
    p = os.path.join(RAIZ, caminho)
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else padrao


def gravar(caminho, dados):
    with open(os.path.join(RAIZ, caminho), "w", encoding="utf-8") as f:
        json.dump(dados, f, ensure_ascii=False, indent=1)
        f.write("\n")


def turno(h):
    return next(n for n, a, b in TURNOS if a <= h < b)


def analisar(rel, modo):
    agora = datetime.now(BRT)
    hist = ler("relatorios/posts_historico.json", {"posts": {}})
    for c in rel["contas"]:
        for p in c["instagram"].get("posts", []):
            atual = hist["posts"].get(p["id"], {})
            hist["posts"][p["id"]] = {**atual, "conta": c["chave"], "tipo": p.get("tipo"), "data": p.get("data"),
                                      "link": p.get("link"), "titulo": (p.get("titulo") or "")[:90],
                                      **{k: p.get(k) for k in ("reach", "views", "likes", "comments", "saved", "shares")},
                                      "atualizado": agora.isoformat(timespec="minutes")}
    gravar("relatorios/posts_historico.json", hist)

    robo = {k: ler(v, {"posts": []})["posts"] for k, v in ARQ_POSTS.items()}
    por_link = {(p.get("link") or "").rstrip("/"): (k, p) for k, lst in robo.items() for p in lst if p.get("link")}
    ja_voltaram = {p.get("origem") for lst in robo.values() for p in lst if p.get("origem")}

    saida = {"gerado_em": agora.isoformat(timespec="minutes"), "contas": {}}
    for chave in ARQ_POSTS:
        posts = [p for p in hist["posts"].values() if p["conta"] == chave and p.get("reach") is not None and p.get("data")
                 and agora - datetime.fromisoformat(p["data"]) > timedelta(days=2)]
        info = {"posts_com_numeros": len(posts)}

        # melhor horário
        if len(posts) >= MIN_POSTS:
            media = sum(p["reach"] for p in posts) / len(posts) or 1
            grupos = {}
            for p in posts:
                d = datetime.fromisoformat(p["data"])
                grupos.setdefault(turno(d.hour), []).append(p["reach"])
                grupos.setdefault(DIAS[d.weekday()], []).append(p["reach"])
            ranking = sorted(((g, sum(v) / len(v), len(v)) for g, v in grupos.items() if len(v) >= 2), key=lambda x: -x[1])
            turnos = [r for r in ranking if r[0] in ("manhã", "tarde", "noite")]
            dias = [r for r in ranking if r[0] in DIAS]
            info["horario"] = {
                "turno": turnos[0][0] if turnos else None,
                "turno_ganho": round((turnos[0][1] / media - 1) * 100) if turnos else None,
                "dia": dias[0][0] if dias else None,
                "dia_ganho": round((dias[0][1] / media - 1) * 100) if dias else None,
                "pior_turno": turnos[-1][0] if len(turnos) > 1 else None,
                "media_alcance": round(media),
            }

        # campeões
        camp = []
        for p in posts:
            if agora - datetime.fromisoformat(p["data"]) < timedelta(days=IDADE_CAMPEAO):
                continue
            k, rp = por_link.get((p.get("link") or "").rstrip("/"), (None, None))
            if not rp or not rp.get("imagens") or rp["id"] in ja_voltaram:
                continue
            nota = ((p.get("saved") or 0) * 3 + (p.get("shares") or 0) * 3 + (p.get("comments") or 0) * 2 + (p.get("likes") or 0)) / max(p["reach"], 1)
            camp.append({"id": rp["id"], "titulo": p.get("titulo"), "link": p.get("link"), "data": p.get("data"),
                         "reach": p["reach"], "saved": p.get("saved"), "shares": p.get("shares"),
                         "imagem": rp["imagens"][0], "nota": round(nota, 4)})
        info["campeoes"] = sorted(camp, key=lambda x: -x["nota"])[:3]

        # fila
        futuros = sorted(p["data_hora"] for p in robo[chave] if p.get("status") == "pendente" and p.get("tipo", "feed") != "story")
        info["fila_ate"] = futuros[-1][:10] if futuros else None
        info["fila_dias"] = (datetime.fromisoformat(futuros[-1]) - agora).days if futuros else 0
        saida["contas"][chave] = info

    anterior = ler("relatorios/analise.json", {})
    saida["avisos"] = anterior.get("avisos", {})
    nomes = {"rodtech": "Rodtech", "gymflow": "GymFlow", "lucra": "Lucra Studio"}

    # fila acabando: uma vez por dia, no relatório da manhã
    hoje = agora.date().isoformat()
    if modo == "atual" and agora.hour < 11 and saida["avisos"].get("fila") != hoje:
        curtas = [f"{nomes[k]} até {i['fila_ate'][8:10]}/{i['fila_ate'][5:7]}" if i["fila_ate"] else f"{nomes[k]} sem posts"
                  for k, i in saida["contas"].items() if i["fila_dias"] < DIAS_FILA]
        if curtas:
            avisar.avisar("Fila de posts acabando", "; ".join(curtas) + ". Peça novos posts ao Claude.", "/calendario")
        saida["avisos"]["fila"] = hoje

    # resumo da semana fechada (segunda de manhã)
    if modo == "semana":
        alc = sum((c["instagram"].get("semana") or {}).get("reach") or 0 for c in rel["contas"])
        seg = ", ".join(f"{c['nome']} {c['instagram'].get('seguidores')}" for c in rel["contas"])
        avisar.avisar("Resumo da semana", f"Alcance somado: {alc}. Seguidores: {seg}.", "/relatorios")

    gravar("relatorios/analise.json", saida)
    print("Análise:", json.dumps({k: {"posts": v["posts_com_numeros"], "fila_ate": v["fila_ate"],
                                      "campeoes": len(v["campeoes"]), "horario": bool(v.get("horario"))}
                                  for k, v in saida["contas"].items()}, ensure_ascii=False))
