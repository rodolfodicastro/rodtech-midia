#!/usr/bin/env python3
"""Junta todos os relatorios/*.json em duas tabelas para a página do relatório:
relatorios/contas.csv (uma linha por conta e semana) e relatorios/posts.csv (posts do feed e Reels).
"""
import csv
import glob
import json
import os

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PASTA = os.path.join(RAIZ, "relatorios")


def n(v):
    return "" if v is None or isinstance(v, (dict, list)) else v


def main():
    contas, posts = [], []
    for arq in sorted(glob.glob(os.path.join(PASTA, "20*.json"))):
        r = json.load(open(arq, encoding="utf-8"))
        ini, fim = r["semana"]["inicio"], r["semana"]["fim"]
        for c in r["contas"]:
            ig, fb, rb = c["instagram"], c["facebook"], c["robo"]
            s, f = ig.get("semana") or {}, fb.get("semana") or {}
            contas.append({
                "semana_inicio": ini, "semana_fim": fim, "chave": c["chave"], "conta": c["nome"],
                "ig_seguidores": n(ig.get("seguidores")),
                "ig_alcance": n(s.get("reach")), "ig_visualizacoes": n(s.get("views")),
                "ig_contas_engajadas": n(s.get("accounts_engaged")), "ig_interacoes": n(s.get("total_interactions")),
                "ig_curtidas": n(s.get("likes")), "ig_comentarios": n(s.get("comments")),
                "ig_compartilhamentos": n(s.get("shares")), "ig_salvos": n(s.get("saves")),
                "ig_visitas_perfil": n(s.get("profile_views")), "ig_cliques_link": n(s.get("profile_links_taps")),
                "fb_seguidores": n(fb.get("seguidores")), "fb_engajamento": n(f.get("page_post_engagements")),
                "fb_visualizacoes": n(f.get("page_media_view")),
                "fb_novos_seguidores": n(f.get("page_daily_follows_unique")),
                "robo_feed": rb.get("feed", 0), "robo_reels": rb.get("reels", 0),
                "robo_stories": rb.get("story", 0), "robo_facebook": rb.get("facebook", 0),
                "robo_erros": rb.get("erros", 0),
            })
            for p in ig.get("posts") or []:
                posts.append({
                    "semana_fim": fim, "chave": c["chave"], "conta": c["nome"], "id": p["id"],
                    "data": p.get("data", "")[:16], "tipo": {"REELS": "Reels", "FEED": "Feed"}.get(p.get("tipo"), p.get("tipo")),
                    "titulo": p.get("titulo", ""), "link": p.get("link") or "",
                    "alcance": n(p.get("reach")), "visualizacoes": n(p.get("views")),
                    "curtidas": n(p.get("likes")), "comentarios": n(p.get("comments")),
                    "salvos": n(p.get("saved")), "compartilhamentos": n(p.get("shares")),
                })
    for nome, linhas in (("contas.csv", contas), ("posts.csv", posts)):
        with open(os.path.join(PASTA, nome), "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(linhas[0].keys()))
            w.writeheader()
            w.writerows(linhas)
    print(f"{len(contas)} linhas de contas, {len(posts)} posts")


if __name__ == "__main__":
    main()
