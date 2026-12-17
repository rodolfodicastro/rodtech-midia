#!/usr/bin/env python3
"""Manda um aviso para o celular do Rodolfo pelo painel (rodtech.com.br/api/push).
Precisa do secret NOTIFY_KEY (o mesmo valor da variável NOTIFY_KEY na Vercel). Sem ele, não faz nada.
Uso em código: avisar.avisar("Título", "Texto", "/relatorios")
Uso no terminal: python3 robo/avisar.py "Título" "Texto" "/painel"
"""
import json
import os
import sys
import urllib.request

URL = "https://rodtech.com.br/api/push"


def avisar(titulo, texto, url="/painel"):
    chave = os.environ.get("NOTIFY_KEY")
    if not chave:
        return False
    req = urllib.request.Request(URL, data=json.dumps({"titulo": titulo, "texto": texto, "url": url}).encode(),
                                 headers={"Content-Type": "application/json", "x-notificar-key": chave}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            print("Aviso enviado:", json.loads(r.read() or b"{}"))
            return True
    except Exception as e:  # noqa: BLE001 — aviso nunca derruba o robô
        print("Aviso não enviado:", str(e)[:200])
        return False


if __name__ == "__main__":
    a = sys.argv[1:] + ["", "", "/painel"]
    avisar(a[0] or "Painel Rodtech", a[1], a[2] or "/painel")
