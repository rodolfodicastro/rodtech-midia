#!/usr/bin/env python3
"""Iniciadores de conversa (ice breakers) do direct: botões com perguntas prontas que aparecem
para quem abre o direct da conta pela primeira vez. Textos em mensagens/config.json ("iniciadores").
A resposta de cada botão é enviada por robo/mensagens.py.

  python3 robo/iniciadores.py          mostra o que está configurado no Instagram
  INICIADORES_APLICAR=1 ...            grava os botões (só se "ativo": true) ou apaga (se false)
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import publicar  # noqa: E402
import mensagens  # noqa: E402


def main():
    cfg = mensagens.config().get("iniciadores", {})
    aplicar = os.environ.get("INICIADORES_APLICAR") == "1"
    for c in mensagens.CONTAS:
        fb = mensagens._fb(c)
        itens = cfg.get("contas", {}).get(c["chave"])
        try:
            if aplicar and itens and cfg.get("ativo"):
                ctas = [{"question": i["pergunta"], "payload": f"INI_{n}"} for n, i in enumerate(itens[:4])]
                fb.chamar("POST", f"{c['pagina']}/messenger_profile", {
                    "platform": "instagram", "ice_breakers": json.dumps([{"call_to_actions": ctas, "locale": "default"}])})
                print(f"{c['nome']}: iniciadores gravados")
            elif aplicar and itens and not cfg.get("ativo"):
                fb.chamar("DELETE", f"{c['pagina']}/messenger_profile", {"platform": "instagram", "fields": json.dumps(["ice_breakers"])})
                print(f"{c['nome']}: iniciadores apagados")
            atual = fb.chamar("GET", f"{c['pagina']}/messenger_profile", {"platform": "instagram", "fields": "ice_breakers"})
            print(f"{c['nome']}: no Instagram agora: {json.dumps(atual.get('data'), ensure_ascii=False)[:400]}")
        except Exception as e:  # noqa: BLE001
            print(f"{c['nome']}: {str(e)[:300]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
