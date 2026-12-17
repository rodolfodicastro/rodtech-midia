#!/usr/bin/env python3
"""Mensagens automáticas no direct do Instagram, só em resposta a quem chamou primeiro.

1. Palavra-chave nos comentários (ex.: comentou "LUCRA"): robo/comentarios.py chama
   enviar_palavra_chave(), que manda a resposta privada (direct) e responde o comentário
   em público com "Te mandei no direct". Uma vez por comentário, até 7 dias depois dele.
2. Boas-vindas no direct (este arquivo, main): quando alguém manda a PRIMEIRA mensagem para a
   conta, o robô responde uma vez com o texto de boas-vindas. Conversa em que a conta já
   escreveu (convite que você mandou à mão, por exemplo) nunca recebe resposta automática.
   Só responde mensagens das últimas 24 h, dentro da janela que a Meta permite.

Textos e modo em mensagens/config.json:
  "modo": "rascunho"  só anota em mensagens/RASCUNHO.md o que mandaria (não envia nada)
  "modo": "ativo"     envia
  "modo": "desligado" não faz nada
Privacidade: este repositório é público, então o estado guarda só um código anônimo da conversa,
a conta, a hora e o status. Nunca o @ nem o texto de quem mandou mensagem.
O robô nunca começa conversa, nunca segue ninguém e nunca manda mensagem para quem não chamou.
"""
import json
import os
import sys
import unicodedata
import re
import hashlib
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import publicar  # noqa: E402
from facebook import Facebook  # noqa: E402

RAIZ = publicar.RAIZ
PASTA = os.path.join(RAIZ, "mensagens")
BRT = timezone(timedelta(hours=-3))
api = publicar.api
CONTAS = [
    {"chave": "rodtech", "nome": "Rodtech", "ig": "17841456073441533", "pagina": "101654386148662"},
    {"chave": "gymflow", "nome": "GymFlow", "ig": "17841453290848004", "pagina": "1563994593455663"},
    {"chave": "lucra", "nome": "Lucra Studio", "ig": "17841450899685570", "pagina": "1525355367322199"},
]


def normal(t):
    return unicodedata.normalize("NFKD", t or "").encode("ascii", "ignore").decode().lower()


def carregar(nome, padrao):
    p = os.path.join(PASTA, nome)
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else padrao


def salvar(nome, dados):
    with open(os.path.join(PASTA, nome), "w", encoding="utf-8") as f:
        json.dump(dados, f, ensure_ascii=False, indent=1)
        f.write("\n")


def config():
    return carregar("config.json", {"modo": "desligado"})


def quando(s):
    return datetime.fromisoformat(s.replace("+0000", "+00:00"))


def _fb(c):
    return Facebook(api, c["pagina"], publicar.url_imagem, publicar.caminho_local, publicar.VERSAO, print)


def enviar(c, fb, recipient, texto):
    """Envia pelo direct. Tenta, em ordem: /{página}/messages e /{ig}/messages com o token da página,
    depois /{ig}/messages com o token do sistema. Se todos falharem, junta os erros."""
    corpo = {"recipient": json.dumps(recipient), "message": json.dumps({"text": texto})}
    erros = []
    for rotulo, fn in ((f"página", lambda: fb.chamar("POST", f"{c['pagina']}/messages", corpo | {"messaging_type": "RESPONSE"})),
                       ("ig+página", lambda: fb.chamar("POST", f"{c['ig']}/messages", corpo)),
                       ("ig+sistema", lambda: api("POST", f"{c['ig']}/messages", corpo))):
        try:
            return fn()
        except Exception as e:  # noqa: BLE001
            erros.append(f"[{rotulo}] {re.sub(r'[0-9]{6,}', '…', str(e))[:160]}")
    raise RuntimeError(" | ".join(erros))


def palavra_chave(chave, texto):
    """Devolve a config da palavra-chave se o comentário a contém (palavra inteira)."""
    cfg = config()
    if cfg.get("modo") == "desligado":
        return None  # comentário segue o fluxo normal de respostas
    pc = cfg.get("palavra_chave", {}).get(chave)
    if not pc:
        return None
    t = normal(texto)
    return pc if any(re.search(rf"\b{re.escape(normal(p))}\b", t) for p in pc["palavras"]) else None


def enviar_palavra_chave(c, comentario_id, pc, modo):
    """Manda o direct privado do comentário. Devolve (status, texto, erro)."""
    texto = pc["direct"][sum(map(ord, comentario_id)) % len(pc["direct"])]
    if modo != "ativo":
        return "proposto", texto, None
    try:
        enviar(c, _fb(c), {"comment_id": comentario_id}, texto)
        return "enviado", texto, None
    except Exception as e:  # noqa: BLE001
        return "erro", texto, str(e)[:300]


def conversas(c, fb):
    campos = "id,updated_time,messages.limit(20){id,from,message,created_time}"
    try:
        return fb.chamar("GET", f"{c['pagina']}/conversations", {"platform": "instagram", "fields": campos, "limit": 25}).get("data", [])
    except Exception:  # noqa: BLE001
        return api("GET", f"{c['ig']}/conversations", {"platform": "instagram", "fields": campos, "limit": 25}).get("data", [])


def escrever_rascunho(estado, modo):
    agora = datetime.now(timezone.utc)
    itens = sorted((v for v in estado.values() if agora - quando(v["quando"]) < timedelta(days=14)),
                   key=lambda v: v["quando"], reverse=True)
    linhas = ["# Mensagens automáticas no direct", "",
              f"Modo atual: **{modo}**. " + ("Nada foi enviado: abaixo está o que o robô mandaria."
                                            if modo == "rascunho" else "As mensagens abaixo foram enviadas."),
              "", "Atualizado em " + datetime.now(BRT).strftime("%d/%m/%Y %H:%M") + " (Brasília). Últimos 14 dias.", ""]
    if not itens:
        linhas += ["Nenhuma mensagem nova.", ""]
    for v in itens:
        hora = quando(v["quando"]).astimezone(BRT).strftime("%d/%m %H:%M")
        st = {"proposto": "mandaria", "enviado": "enviada", "erro": "falhou"}[v["status"]]
        linhas += [f"- {hora} · **{v['conta']}** · {v['tipo']}: {st}" + (f" ({v['erro']})" if v.get("erro") else "")]
    linhas += ["", "O conteúdo das conversas não fica aqui (este repositório é público): veja no direct do Instagram.",
               "Textos enviados: mensagens/config.json.", ""]
    with open(os.path.join(PASTA, "RASCUNHO.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(linhas) + "\n")


def main():
    cfg = config()
    modo = cfg.get("modo", "rascunho")
    if modo == "desligado":
        print("Mensagens automáticas desligadas.")
        return 0
    if not publicar.TOKEN:
        print("Falta IG_ACCESS_TOKEN.")
        return 0
    estado = carregar("estado.json", {})
    agora = datetime.now(timezone.utc)
    enviadas = 0
    for c in CONTAS:
        texto = cfg.get("boas_vindas", {}).get(c["chave"])
        if not texto:
            continue
        fb = _fb(c)
        try:
            lista = conversas(c, fb)
        except Exception as e:  # noqa: BLE001
            print(f"{c['nome']}: não consegui ler o direct ({str(e)[:220]})")
            continue
        print(f"{c['nome']}: {len(lista)} conversa(s) no direct")
        ini = cfg.get("iniciadores", {})
        perguntas = {normal(i["pergunta"]).strip(): i["resposta"] for i in ini.get("contas", {}).get(c["chave"], [])} if ini.get("ativo") else {}
        for conv in lista:
            msgs = (conv.get("messages") or {}).get("data", [])
            if not msgs:
                continue
            # botão de iniciador de conversa: a pergunta chega como mensagem da pessoa
            respondeu_botao = False
            for m in sorted(msgs, key=lambda m: m["created_time"]):
                de = (m.get("from") or {}).get("id")
                resp = perguntas.get(normal(m.get("message")).strip())
                if not resp or de in (c["ig"], c["pagina"]) or agora - quando(m["created_time"]) > timedelta(hours=23):
                    continue
                k = c["chave"] + ":ini:" + hashlib.sha256(m["id"].encode()).hexdigest()[:16]
                if k in estado:
                    respondeu_botao = True
                    continue
                base = {"conta": c["nome"], "tipo": "botão do direct", "quando": m["created_time"]}
                if modo != "ativo" or enviadas >= cfg.get("max_por_execucao", 10):
                    estado[k] = base | {"status": "proposto"}
                else:
                    try:
                        enviar(c, fb, {"id": de}, resp)
                        estado[k] = base | {"status": "enviado", "enviado_em": agora.isoformat(timespec="seconds")}
                        enviadas += 1
                    except Exception as e:  # noqa: BLE001
                        estado[k] = base | {"status": "erro", "erro": re.sub(r"\d{6,}", "…", str(e))[:200]}
                respondeu_botao = True
            if respondeu_botao:
                continue  # quem tocou num botão já recebeu a resposta certa: sem boas-vindas genéricas
            nossas = [m for m in msgs if (m.get("from") or {}).get("id") in (c["ig"], c["pagina"])]
            recente = max(m["created_time"] for m in msgs)
            if agora - quando(recente) < timedelta(hours=2):
                # diagnóstico sem dados pessoais: quantas mensagens, de quem (nossa/dela) e idade
                print(f"  {c['nome']} conversa recente: {len(msgs)} msg, nossas={len(nossas)}, "
                      f"ids_conta={[ (m.get('from') or {}).get('id') == c['ig'] for m in msgs][:5]}, "
                      f"ultima há {int((agora - quando(recente)).total_seconds() // 60)} min")
            delas = [m for m in msgs if m not in nossas]
            if nossas or not delas or len(msgs) >= 20:
                continue  # a conta já falou nessa conversa (ou é longa demais para ter certeza)
            ultima = max(delas, key=lambda m: m["created_time"])
            pessoa = ultima.get("from") or {}
            chave = c["chave"] + ":" + hashlib.sha256(f"{c['chave']}:{pessoa.get('id')}".encode()).hexdigest()[:16]
            if chave in estado and estado[chave]["status"] in ("enviado", "proposto") or not pessoa.get("id"):
                continue
            if agora - quando(ultima["created_time"]) > timedelta(hours=23):
                continue
            base = {"conta": c["nome"], "tipo": "boas-vindas", "quando": ultima["created_time"]}
            if modo != "ativo" or enviadas >= cfg.get("max_por_execucao", 10):
                estado[chave] = base | {"status": "proposto"}
                continue
            try:
                enviar(c, fb, {"id": pessoa["id"]}, texto)
                estado[chave] = base | {"status": "enviado", "enviado_em": agora.isoformat(timespec="seconds")}
                enviadas += 1
            except Exception as e:  # noqa: BLE001
                estado[chave] = base | {"status": "erro", "erro": re.sub(r"\d{6,}", "…", str(e))[:200]}
                print(f"Erro ao responder direct {c['nome']}: {e}")
    # a política de privacidade promete apagar o registro depois de 90 dias
    estado = {k: v for k, v in estado.items() if agora - quando(v["quando"]) < timedelta(days=90)}
    salvar("estado.json", estado)
    escrever_rascunho(estado, modo)
    print(f"Direct: modo {modo}, {enviadas} enviada(s) agora.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
