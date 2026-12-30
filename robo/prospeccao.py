#!/usr/bin/env python3
"""Sugere perfis de profissionais da beleza para o @lucrastudio seguir (a pessoa segue à mão).

Só lê dados públicos pela API oficial da Meta:
1. Busca posts recentes e em alta em hashtags do ramo (prospeccao/config.json). A Meta permite
   30 hashtags diferentes por semana, então o robô usa algumas por dia, em rodízio.
2. Junta os @perfis citados nas legendas desses posts e os de prospeccao/sementes.txt.
3. Consulta cada perfil (Business Discovery: só contas comerciais ou de criador) e fica com quem
   tem bio de beleza e um número de seguidores de profissional, não de marca grande.
4. Grava as novas sugestões em prospeccao/sugestoes.json. Quem segue, quem seguiu de volta e quem
   recebeu convite é marcado na página do site (rodtech.com.br/prospeccao), não aqui.

Nunca segue ninguém nem manda mensagem.
"""
import json
import os
import re
import sys
import unicodedata
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import publicar  # noqa: E402

RAIZ = publicar.RAIZ
PASTA = os.path.join(RAIZ, "prospeccao")
BRT = timezone(timedelta(hours=-3))
api = publicar.api


def normal(t):
    return unicodedata.normalize("NFKD", t or "").encode("ascii", "ignore").decode().lower()


def carregar(nome, padrao):
    p = os.path.join(PASTA, nome)
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else padrao


def desempenho_tags(negocio):
    """Pede ao painel (rodtech.com.br) o retorno de cada hashtag. Fora do GitHub Actions, segue sem aprender."""
    import urllib.request
    import avisar
    jwt = avisar.identidade()
    if not jwt:
        return {}
    try:
        req = urllib.request.Request("https://www.rodtech.com.br/api/prospeccao?desempenho=1&negocio=" + negocio, headers={"Authorization": "Bearer " + jwt})
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.loads(r.read()).get("tags", {})
    except Exception as e:  # noqa: BLE001
        print("Desempenho das hashtags indisponível:", str(e)[:150])
        return {}


def nota(texto, sinais):
    """Quanto a legenda parece ser de um negócio (e não de uma pessoa física). Cada grupo conta uma vez."""
    t = normal(texto)
    return sum(peso for peso, padrao in sinais if re.search(padrao, t))


def buscar(negocio):
    # o Lucra continua na raiz de prospeccao/; os outros têm a própria pasta
    global PASTA
    PASTA = os.path.join(RAIZ, "prospeccao") if negocio == "lucra" else os.path.join(RAIZ, "prospeccao", negocio)
    cfg = carregar("config.json", {})
    # cada conta usa o próprio token (e a própria cota de 30 hashtags por semana)
    publicar.TOKEN = os.environ.get(cfg.get("token_env", "IG_ACCESS_TOKEN"), "").strip()
    if not publicar.TOKEN:
        print(f"{negocio}: falta o token {cfg.get('token_env')}.")
        return 1
    ig = cfg["conta_ig"]
    sinais = cfg.get("sinais") or []
    sug = carregar("sugestoes.json", {"perfis": {}, "hashtags": {}})
    perfis, ht_ids = sug["perfis"], sug.setdefault("hashtags", {})
    vistos = set(perfis) | set(sug.get("descartados_auto", []))
    ignorar = set(cfg.get("ignorar", []))
    hoje = datetime.now(BRT).date()
    avisos = []

    # 1. hashtags do dia, em rodízio
    tags = cfg["hashtags"]
    n = cfg.get("hashtags_por_dia", 4)
    # 3 buscas por dia (manhã, tarde, noite), cada uma com um grupo diferente. Todas as hashtags
    # da lista entram na semana; a lista fica abaixo de 30 por causa do limite da Meta.
    turno = min(2, datetime.now(BRT).hour // 8)
    # garimpo que aprende: o painel conta, por hashtag, quantas pessoas você seguiu e quantas seguiram de volta.
    # As 3 hashtags com melhor retorno (com pelo menos 3 seguidos) entram em toda busca; o resto continua no rodízio.
    desempenho = desempenho_tags(negocio)
    def taxa(t):
        d = desempenho.get(t) or {}
        return (d.get("voltaram", 0) + 1) / (d.get("seguidos", 0) + 3)
    fixas = [t for t in sorted(tags, key=taxa, reverse=True) if (desempenho.get(t) or {}).get("seguidos", 0) >= 3][:3]
    resto = [t for t in tags if t not in fixas]
    m = max(0, min(n, len(tags)) - len(fixas))
    ini = ((hoje.toordinal() * 3 + turno) * max(m, 1)) % max(len(resto), 1)
    do_dia = fixas + [resto[(ini + i) % len(resto)] for i in range(min(m, len(resto)))]
    sug_desempenho = {t: {**(desempenho.get(t) or {}), "taxa": round(taxa(t), 3), "fixa": t in fixas} for t in tags if desempenho.get(t)}
    candidatos = {}
    posts_dia = []
    for tag in do_dia:
        try:
            if tag not in ht_ids:
                r = api("GET", "ig_hashtag_search", {"user_id": ig, "q": tag})
                ht_ids[tag] = (r.get("data") or [{}])[0].get("id")
            hid = ht_ids[tag]
            if not hid:
                continue
            for borda in ("recent_media", "top_media"):
                r = api("GET", f"{hid}/{borda}", {"user_id": ig, "fields": "caption,permalink,timestamp,like_count,comments_count,media_type", "limit": 50})
                for m in r.get("data", []):
                    pontos_post = nota(m.get("caption"), sinais) if sinais else None
                    if pontos_post is not None and pontos_post < cfg.get("nota_minima", 3):
                        continue  # legenda com cara de pessoa física: nem entra na fila
                    if m.get("permalink"):
                        posts_dia.append({"tag": tag, "link": m["permalink"], "legenda": (m.get("caption") or "")[:220],
                                          "quando": m.get("timestamp"), "curtidas": m.get("like_count"),
                                          "comentarios": m.get("comments_count"), "tipo": m.get("media_type"),
                                          **({"nota": pontos_post} if pontos_post is not None else {})})
                    for u in re.findall(r"@([A-Za-z0-9._]{3,30})", m.get("caption") or ""):
                        u = u.rstrip(".").lower()
                        candidatos.setdefault(u, {"origem": f"#{tag}", "post": m.get("permalink")})
        except Exception as e:  # noqa: BLE001
            avisos.append(f"#{tag}: {str(e)[:180]}")
    for linha in open(os.path.join(PASTA, "sementes.txt"), encoding="utf-8") if os.path.exists(os.path.join(PASTA, "sementes.txt")) else []:
        u = linha.strip().lstrip("@").lower()
        if u and not u.startswith("#"):
            candidatos.setdefault(u, {"origem": "lista manual", "post": None})

    # 2. consulta os perfis novos
    bio_ok = re.compile(cfg["bio_beleza"]) if cfg.get("bio_beleza") else None
    # público fora do Lucra por enquanto (ex.: barbearias): fica de fora das sugestões e do garimpo
    fora = re.compile(cfg["excluir_texto"], re.I) if cfg.get("excluir_texto") else None
    local = re.compile(cfg.get("bio_local") or r"(?!)")
    novos, consultas = [], 0
    descartados = set(sug.get("descartados_auto", []))
    for u, info in candidatos.items():
        if not bio_ok or u in vistos or u in ignorar or consultas >= cfg.get("consultas_de_perfil_por_dia", 60):
            continue
        consultas += 1
        try:
            r = api("GET", ig, {"fields": f"business_discovery.username({u}){{username,name,biography,followers_count,media_count,website}}"})
            p = r.get("business_discovery") or {}
        except Exception as e:  # noqa: BLE001
            msg = str(e)
            if "encontrar o usu" in msg or "Invalid user id" in msg or "Cannot find User" in msg or "(#110)" in msg or "not a business" in msg.lower():
                descartados.add(u)  # conta pessoal ou inexistente: a API não mostra
            else:
                avisos.append(f"@{u}: {msg[:160]}")
            continue
        bio = normal((p.get("biography") or "") + " " + (p.get("name") or ""))
        seg = p.get("followers_count") or 0
        if not bio_ok.search(bio) or (fora and fora.search(bio + " " + u)) or not (cfg["seguidores_min"] <= seg <= cfg["seguidores_max"]):
            descartados.add(u)
            continue
        pontos = (3 if local.search(bio) else 0) + (1 if seg < 5000 else 0) + (1 if (p.get("media_count") or 0) > 30 else 0)
        novos.append({"usuario": p.get("username") or u, "nome": p.get("name") or "", "bio": (p.get("biography") or "")[:300],
                      "seguidores": seg, "posts": p.get("media_count"), "site": p.get("website") or "",
                      "local": bool(local.search(bio)), "pontos": pontos, "origem": info["origem"],
                      "post_origem": info["post"], "sugerido_em": hoje.isoformat()})
    novos.sort(key=lambda x: (-x["pontos"], x["seguidores"]))
    for p in novos[: cfg.get("sugestoes_por_dia", 15)]:
        perfis[p["usuario"].lower()] = p
    # posts do dia nas hashtags: garimpo manual (a API não diz quem postou, o link abre o post)
    antigos = {x["link"] for x in sug.get("posts", [])}
    limite = (hoje - timedelta(days=3)).isoformat()
    # no máximo N posts por hashtag, para uma tag grande não esconder as outras profissões
    frescos, vistos_link, por_tag = [], set(), {}
    for m in sorted(posts_dia, key=lambda x: (x.get("nota") or 0, x.get("quando") or ""), reverse=True):
        if m["link"] in vistos_link or (m.get("quando") or "")[:10] < limite or (fora and fora.search(m["tag"] + " " + (m.get("legenda") or ""))):
            continue
        if por_tag.get(m["tag"], 0) >= cfg.get("posts_por_tag", 8):
            continue
        por_tag[m["tag"]] = por_tag.get(m["tag"], 0) + 1
        vistos_link.add(m["link"])
        frescos.append(m | {"novo": m["link"] not in antigos})
    manter = [x for x in sug.get("posts", []) if (x.get("quando") or "")[:10] >= limite and x["link"] not in vistos_link
              and not (fora and fora.search(x.get("tag", "") + " " + (x.get("legenda") or "")))]
    # quem postou: a busca por hashtag não diz, mas o embed oficial do post (oEmbed) diz
    autores = {x["link"]: x["autor"] for x in sug.get("posts", []) if x.get("autor")}
    consultas_embed = 0
    for m in frescos[: cfg.get("posts_por_dia", 60)] + manter:
        if m.get("autor") or autores.get(m["link"]):
            m["autor"] = m.get("autor") or autores[m["link"]]
            continue
        if consultas_embed >= cfg.get("embeds_por_execucao", 80):
            continue
        consultas_embed += 1
        try:
            r = api("GET", "instagram_oembed", {"url": m["link"], "omitscript": "true"})
            achado = re.search(r"\(@([A-Za-z0-9._]{1,30})\)", r.get("html") or "") or \
                re.search(r"instagram\.com/([A-Za-z0-9._]{1,30})/?\?utm_source=ig_embed", r.get("html") or "")
            nome = (r.get("author_name") or "").lstrip("@")
            autor = nome if re.fullmatch(r"[A-Za-z0-9._]{1,30}", nome) else (achado.group(1) if achado else "")
            if autor:
                m["autor"] = autor.lower()
            elif consultas_embed <= 2:
                avisos.append("oEmbed sem autor: " + json.dumps({k: (v[:120] if isinstance(v, str) else v) for k, v in r.items()}, ensure_ascii=False)[:300])
        except Exception as e:  # noqa: BLE001
            if consultas_embed <= 2:
                avisos.append(f"oEmbed: {str(e)[:200]}")
    sug["posts"] = (frescos[: cfg.get("posts_por_dia", 60)] + manter)[:200]
    sug["descartados_auto"] = sorted(descartados)[-3000:]
    sug["atualizado_em"] = datetime.now(BRT).isoformat(timespec="minutes")
    sug["desempenho_tags"] = sug_desempenho
    sug["ultima_execucao"] = {"hashtags": do_dia, "fixas": fixas, "posts_por_tag": por_tag, "autores": sum(1 for x in sug["posts"] if x.get("autor")), "candidatos": len(candidatos), "consultados": consultas,
                              "novos": min(len(novos), cfg.get("sugestoes_por_dia", 15)), "posts": len(sug["posts"]), "avisos": avisos[:20]}
    with open(os.path.join(PASTA, "sugestoes.json"), "w", encoding="utf-8") as f:
        json.dump(sug, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print(negocio, json.dumps(sug["ultima_execucao"], ensure_ascii=False))
    return 0


def main():
    falhas = 0
    for negocio in sys.argv[1:] or ["lucra", "gymflow", "rodtech"]:
        try:
            falhas += buscar(negocio)
        except Exception as e:  # noqa: BLE001 (um negócio com problema não impede os outros)
            print(f"{negocio}: {str(e)[:300]}")
            falhas += 1
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main())
