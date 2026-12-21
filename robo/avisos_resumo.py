#!/usr/bin/env python3
"""Junta o que os robôs anotaram nesta rodada e manda UM aviso claro no celular:
qual post, de qual conta, o motivo, e se o robô vai tentar de novo sozinho ou se já resolveu.
Uso no workflow: python3 robo/avisos_resumo.py "<rodtech>" "<gymflow>" "<lucra>"  (outcome de cada passo)
"""
import json
import os
import sys
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import avisar  # noqa: E402

ARQ = os.environ.get("AVISOS_ARQUIVO", "/tmp/avisos_robo.jsonl")
TIPOS = {"story": "Story", "reels": "Reels", "feed": "Post"}


def quando(iso):
    try:
        return datetime.fromisoformat(iso).strftime("%d/%m %H:%M")
    except (TypeError, ValueError):
        return ""


def motivo(erro):
    e = (erro or "").lower()
    if "encontrar a mídia" in e or "not found" in e:
        return "a Meta não achou a mídia na hora de publicar"
    if "token" in e or "oauth" in e or "session" in e:
        return "o acesso à Meta (token) precisa ser renovado"
    if "processing" in e:
        return "a Meta não conseguiu processar o vídeo"
    if "timeout" in e or "timed out" in e or "connection" in e:
        return "a conexão com a Meta caiu"
    return (erro or "erro desconhecido")[:90]


def main():
    resultados = dict(zip(["Rodtech", "GymFlow", "Lucra"], sys.argv[1:4]))
    itens = []
    if os.path.exists(ARQ):
        with open(ARQ, encoding="utf-8") as f:
            itens = [json.loads(l) for l in f if l.strip()]

    linhas, resolvidos, definitivo = [], [], False
    for a in itens:
        nome = f"{TIPOS.get(a.get('tipo'), 'Post')} {a['conta']} de {quando(a.get('hora'))}"
        if a["evento"] == "resolvido":
            resolvidos.append(f"{nome} publicado na {a.get('tentativa')}ª tentativa ✅")
        elif a["evento"] == "falha":
            if a.get("vai_tentar"):
                linhas.append(f"{nome}: {motivo(a.get('erro'))}. Tento de novo em 15 min.")
            else:
                definitivo = True
                linhas.append(f"{nome} NÃO saiu: {motivo(a.get('erro'))}. Dá para republicar pelo painel.")
        elif a["evento"] == "atrasado":
            definitivo = True
            linhas.append(f"{nome} passou do horário e não foi publicado.")
        elif a["evento"] == "token":
            definitivo = True
            linhas.append(f"{a['conta']}: {motivo(a.get('erro'))}. Nada foi publicado.")

    # passo que falhou sem anotar nada (ex.: queda do GitHub)
    for conta, res in resultados.items():
        if res == "failure" and not any(a["conta"] == conta for a in itens):
            definitivo = True
            linhas.append(f"{conta}: o robô parou antes de publicar (instabilidade do GitHub ou da Meta). A próxima rodada tenta de novo.")

    if linhas:
        titulo = "Post não publicado" if definitivo else "Robô vai tentar de novo"
        avisar.avisar(titulo, " · ".join(linhas + resolvidos)[:230], "/painel")
    elif resolvidos:
        avisar.avisar("Resolvido", " · ".join(resolvidos)[:230], "/painel")
    return 1 if any(r == "failure" for r in resultados.values()) else 0


if __name__ == "__main__":
    sys.exit(main())
