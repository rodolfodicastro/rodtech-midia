#!/usr/bin/env python3
"""Manda um aviso para o celular do Rodolfo pelo painel (rodtech.com.br/api/push).
O painel confere que o pedido veio deste robô pela identidade do GitHub Actions (OIDC: o workflow precisa de
"permissions: id-token: write"), sem senha guardada. Fora do GitHub Actions, não faz nada.
Uso em código: avisar.avisar("Título", "Texto", "/relatorios")
Uso no terminal: python3 robo/avisar.py "Título" "Texto" "/painel"
"""
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

URL = "https://www.rodtech.com.br/api/push"  # o domínio sem www redireciona para cá


def identidade():
    """Token OIDC do GitHub Actions para o painel (audience rodtech-painel). None fora do Actions."""
    url, tok = os.environ.get("ACTIONS_ID_TOKEN_REQUEST_URL"), os.environ.get("ACTIONS_ID_TOKEN_REQUEST_TOKEN")
    if not url or not tok:
        return None
    try:
        req = urllib.request.Request(url + "&audience=rodtech-painel", headers={"Authorization": "Bearer " + tok})
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.loads(r.read())["value"]
    except Exception as e:  # noqa: BLE001
        print("Sem identidade do GitHub:", str(e)[:150])
        return None


def avisar(titulo, texto, url="/painel"):
    jwt = identidade()
    if not jwt:
        return False
    req = urllib.request.Request(URL, data=json.dumps({"titulo": titulo, "texto": texto, "url": url}).encode(),
                                 headers={"Content-Type": "application/json", "Authorization": "Bearer " + jwt}, method="POST")
    try:
        try:
            r = urllib.request.urlopen(req, timeout=20)
        except urllib.error.HTTPError as e:
            if e.code not in (301, 302, 307, 308) or not e.headers.get("Location"):
                raise
            # o domínio redireciona (ex.: para www): repete o POST no endereço final
            novo = urllib.parse.urljoin(URL, e.headers["Location"])
            req = urllib.request.Request(novo, data=req.data, headers=dict(req.header_items()), method="POST")
            r = urllib.request.urlopen(req, timeout=20)
        with r:
            print("Aviso enviado:", json.loads(r.read() or b"{}"))
            return True
    except Exception as e:  # noqa: BLE001 — aviso nunca derruba o robô
        print("Aviso não enviado:", str(e)[:200])
        return False


if __name__ == "__main__":
    a = sys.argv[1:] + ["", "", "/painel"]
    avisar(a[0] or "Painel Rodtech", a[1], a[2] or "/painel")
