# Campanha "30 dias grátis, sem cartão" do @lucrastudio (19/12/2026 a 17/01/2027).
# Entra NO MEIO da fila que já existe (lucra/posts.json), em dias e horários que ainda estão livres.
#
# O que é verdade hoje (conferido no app, repositório monanails):
# - 30 dias de teste, sem cartão de crédito, com acesso completo (agenda, link de agendamento,
#   lembrete no WhatsApp, radar de retorno, lucro real, custos fixos, meta, relatórios, ficha de anamnese).
# - Depois: R$ 29,90/mês ou R$ 299/ano (2 meses grátis), sem fidelidade.
# - Se não assinar, nada é cobrado e os dados continuam salvos.
#
# Uso:
#   python3 lucra/campanha_30dias.py           # gera as artes que faltam e coloca os posts na fila
#   python3 lucra/campanha_30dias.py --artes   # só gera as artes (para revisar antes)
#   python3 lucra/campanha_30dias.py --refazer # gera de novo todas as artes da campanha
import asyncio, json, os, sys
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI)
import social
from social import e, h, kick, LOGO, bg, doc, FEED, STORY, slide_feed, slide_story, render_reels
from conteudo import TAGS, MUSICA

NOTA = "30 dias grátis · sem cartão"
CAMPANHA = "teste-30-dias"

# Os textos fixos das artes passam a falar do teste grátis
_offer_original = social.offer
social.offer = lambda nota=NOTA: _offer_original(nota)

RODAPE = ("\n\n🎁 Lucra Studio grátis por 30 dias, sem cartão de crédito. Tudo liberado, sem trava."
          "\nDepois, só assina se fizer sentido: R$ 29,90/mês, sem fidelidade."
          "\n👉 Comenta LUCRA que eu te mando o link no direct 💜"
          "\nOu toca no link da bio.")

# ---------- artes extras (só desta campanha) ----------
SELO = ('<div style="display:inline-flex;align-items:baseline;gap:22px">'
        '<span class="h" style="font-size:300px;line-height:.85;color:#7262E8">30</span>'
        '<span class="h" style="font-size:96px;line-height:1">dias<br><span class="ok">grátis</span></span></div>')

def gratis_feed(s, i, n):
    cnt = f'<div class="cnt">{i}/{n}</div>' if n > 1 else ''
    top = f'<div class="z top"><div class="logo">{LOGO}</div>{cnt}</div>'
    mid = (f'<div class="z">{kick(s.get("kick", "Novidade"))}<div style="margin:46px 0 40px">{SELO}</div>'
           f'{h(s["h"], s.get("sz", "s"))}<div class="p" style="margin-top:26px">{e(s.get("p", ""))}</div></div>')
    return top + mid + social.offer()

def gratis_story(s):
    top = f'<div class="z top"><div class="logo">{LOGO}</div><div class="tag">{e(s.get("tag", ""))}</div></div>'
    mid = (f'<div class="z">{kick(s.get("kick", "Novidade"))}<div style="margin:56px 0 48px">{SELO}</div>'
           f'{h(s["h"], s.get("sz", "s"))}<div class="p" style="margin-top:30px">{e(s.get("p", ""))}</div></div>')
    return top + mid + social.offer()

def feed_slide(s, i, n):
    return gratis_feed(s, i, n) if s['t'] == 'gratis' else slide_feed(s, i, n)

def story_slide(s):
    return gratis_story(s) if s['t'] == 'gratis' else slide_story(s)

# ---------- FEED (8) ----------
FEED_POSTS = [
 {"id": "2026-12-20_c30-lancamento", "data": "2026-12-18T13:30", "slides": [
   {"t": "gratis", "kick": "Novidade no Lucra", "h": "Teste o Lucra Studio *inteiro*, sem cartão.",
    "p": "Agenda, clientes e lucro real. Tudo liberado, por um mês."}],
  "legenda": "Novidade que a gente estava querendo te contar faz tempo: agora o Lucra Studio é grátis por 30 dias. 💜\n\nSem cartão de crédito, sem versão limitada, sem trava. Você usa o app completo no seu studio, com a sua agenda de verdade, e só assina se fizer sentido."},

 {"id": "2026-12-22_c30-como-funciona", "data": "2026-12-22T11:30", "slides": [
   {"t": "capa", "kick": "30 dias grátis", "h": "Como funciona o *teste grátis*", "p": "Sem cartão. Sem pegadinha. Em 3 passos."},
   {"t": "passo", "n": "01", "h": "Crie sua conta em *2 minutos*", "p": "Só nome e e-mail. Nenhum dado de cartão é pedido."},
   {"t": "passo", "n": "02", "h": "Use *tudo*, por 30 dias", "p": "Agenda, link de agendamento, lembrete no WhatsApp, radar de retorno, lucro real e relatórios."},
   {"t": "passo", "n": "03", "h": "Gostou? *Assina*. Não gostou? Nada acontece.", "sz": "s", "p": "Nenhuma cobrança automática. Seus dados continuam salvos se quiser voltar depois."},
   {"t": "cta", "h": "Um mês para ver o seu *lucro real*", "p": "Com os seus atendimentos, os seus custos e as suas clientes."}],
  "legenda": "Muita gente perguntou como funciona o teste grátis do Lucra. Então aqui vai, sem letra miúda. 👇\n\nVocê cria a conta sem cartão, usa tudo por 30 dias e, no fim, decide. Se não assinar, nada é cobrado."},

 {"id": "2026-12-26_c30-duvidas", "data": "2026-12-26T13:00", "slides": [
   {"t": "capa", "kick": "Teste grátis", "h": "As 4 dúvidas que *todo mundo* tem", "p": "Antes de testar o Lucra por 30 dias."},
   {"t": "passo", "n": "01", "h": "Precisa de *cartão*?", "p": "Não. Você cria a conta só com nome e e-mail."},
   {"t": "passo", "n": "02", "h": "É uma versão *limitada*?", "p": "Não. Nos 30 dias você usa o Lucra completo, igual a quem já assina."},
   {"t": "passo", "n": "03", "h": "Vai cobrar *sozinho* no fim?", "p": "Não. Só existe cobrança se você escolher um plano e assinar."},
   {"t": "passo", "n": "04", "h": "E se eu *não* assinar?", "p": "O acesso pausa e seus dados ficam salvos. Assinou depois, está tudo lá."},
   {"t": "cta", "h": "Ficou alguma *dúvida*?", "p": "Comenta aqui ou chama no direct. A gente responde."}],
  "legenda": "Separamos as perguntas que mais chegam no nosso direct sobre o teste grátis. 💬\n\nSalva para mandar para aquela amiga que também precisa organizar o studio."},

 {"id": "2026-12-29_c30-sem-trava", "data": "2026-12-29T11:00", "slides": [
   {"t": "lista", "h": "Nos 30 dias, *tudo* liberado:", "itens": [
     "Agenda e link de agendamento na bio", "Lembrete no WhatsApp com um toque", "Radar de clientes que sumiram",
     "Lucro real, com taxas da maquininha", "Custos fixos e contas a vencer", "Meta do mês e relatórios", "Ficha de anamnese por link"]},
   {"t": "frase", "kick": "Sem trava", "h": "Nada fica *escondido* atrás de um plano pago.", "p": "O que você testa é exatamente o que você assina."}],
  "legenda": "Teste grátis que só libera metade do app não dá para chamar de teste. 🙅‍♀️\n\nNo Lucra, os 30 dias são com tudo liberado. Assim você descobre de verdade se ele faz diferença no seu studio."},

 {"id": "2027-01-03_c30-janeiro", "data": "2027-01-03T12:00", "slides": [
   {"t": "capa", "kick": "Ano novo, studio organizado", "h": "Comece *2027* com o caixa em ordem", "p": "E sem gastar nada no primeiro mês."},
   {"t": "passo", "n": "01", "h": "Cadastre seus *serviços*", "p": "Preço e duração de cada um. Isso já monta o seu link de agendamento."},
   {"t": "passo", "n": "02", "h": "Lance os custos *fixos*", "p": "Aluguel, luz, internet, material. Uma vez só, e o mês já nasce organizado."},
   {"t": "passo", "n": "03", "h": "Atenda e *conclua*", "p": "A cada atendimento concluído, o lucro de janeiro se atualiza sozinho."},
   {"t": "cta", "h": "Em fevereiro você *já sabe* quanto sobrou", "sz": "s", "p": "E decide se o Lucra fica no seu studio."}],
  "legenda": "Janeiro é o mês perfeito para testar: começa do zero, com tudo anotado desde o dia 1. 🗓️\n\nSão 30 dias grátis, sem cartão. No fim do mês você tem o seu primeiro fechamento com lucro real."},

 {"id": "2027-01-07_c30-roteiro", "data": "2027-01-07T11:30", "slides": [
   {"t": "capa", "kick": "Guia do teste", "h": "Como aproveitar os *30 dias* grátis", "p": "Um roteiro, semana a semana."},
   {"t": "passo", "n": "S1", "h": "Monte a *base*", "p": "Serviços, horários de atendimento e custos fixos. Coloque o link de agendamento na bio."},
   {"t": "passo", "n": "S2", "h": "Use a *agenda* de verdade", "p": "Marque, confirme pelo WhatsApp e conclua cada atendimento no app."},
   {"t": "passo", "n": "S3", "h": "Traga quem *sumiu*", "p": "Abra o radar de retorno e mande os convites prontos para as clientes que passaram do prazo."},
   {"t": "passo", "n": "S4", "h": "Olhe o *resultado*", "p": "Quanto entrou, quanto saiu e quanto sobrou. Aí você decide."},
   {"t": "cta", "h": "Salva esse *roteiro*", "p": "E começa hoje, sem cartão."}],
  "legenda": "Quem testa direitinho tira muito mais do teste. Por isso montamos esse roteiro de 4 semanas. ✅\n\nSalva o post e vai seguindo uma semana de cada vez."},

 {"id": "2027-01-12_c30-faz-sentido", "data": "2027-01-12T12:30", "slides": [
   {"t": "frase", "kick": "Sem pressão", "h": "Só assina se *fizer sentido* para o seu studio.",
    "p": "Por isso são 30 dias grátis, sem cartão. Tempo de sobra para você decidir com calma."}],
  "legenda": "A gente prefere uma cliente que assina porque viu o resultado do que uma que assinou no impulso. 💜\n\nTesta por um mês inteiro. Se o Lucra não fizer diferença no seu dia a dia, tudo bem. Se fizer, você já sabe onde encontrar."},

 {"id": "2027-01-16_c30-depois", "data": "2027-01-16T11:00", "slides": [
   {"t": "capa", "kick": "Transparência", "h": "E depois dos *30 dias*?", "p": "Quanto custa, sem surpresa."},
   {"t": "preco"},
   {"t": "cta", "h": "Primeiro você *testa*", "p": "Um mês inteiro, com tudo liberado e sem cartão."}],
  "legenda": "Preço é a primeira pergunta de quem está testando. Então aqui está, sem rodeio. 💳\n\nDepois dos 30 dias grátis: R$ 29,90 por mês, ou R$ 299 por ano com 2 meses grátis. Sem fidelidade, cancela quando quiser."},
]

# ---------- REELS (6) ----------
REELS = [
 {"id": "2026-12-19_c30-reels-novidade", "data": "2026-12-18T20:30", "cenas": [
   {"dur": 3.0, "linhas": [("kick", "Novidade"), ("hm", "O Lucra ficou *grátis* por 30 dias.")]},
   {"dur": 2.6, "linhas": [("hm", "Sem *cartão* de crédito.")]},
   {"dur": 2.6, "linhas": [("hm", "E sem *trava* nenhuma.")]},
   {"dur": 3.4, "linhas": [("hs", "Com tudo liberado:"), ("li", "Agenda e link na bio"), ("li", "Lembrete no WhatsApp"), ("lim", "Lucro real do mês")]},
   {"dur": 3.6, "linhas": [("offer", NOTA)]}],
  "legenda": "Sim, é isso mesmo: 30 dias de Lucra Studio completo, sem cartão de crédito. 🎁"},

 {"id": "2026-12-21_c30-reels-pov", "data": "2026-12-21T20:00", "cenas": [
   {"dur": 2.8, "linhas": [("kick", "POV"), ("hm", "Você queria organizar o studio...")]},
   {"dur": 3.0, "linhas": [("hm", "Mas não queria pagar *antes* de testar.")]},
   {"dur": 2.8, "linhas": [("h", "Agora *não precisa*.")]},
   {"dur": 3.2, "linhas": [("num", "30"), ("hs", "dias grátis, sem cartão e sem *trava*")]},
   {"dur": 3.6, "linhas": [("offer", NOTA)]}],
  "legenda": "Testar antes de pagar. Do jeito que deveria ser. 💜"},

 {"id": "2026-12-27_c30-reels-passos", "data": "2026-12-27T18:30", "cenas": [
   {"dur": 2.8, "linhas": [("hm", "Testar o Lucra leva *2 minutos*.")]},
   {"dur": 2.8, "linhas": [("num", "1"), ("hs", "Toca no *link da bio*")]},
   {"dur": 2.8, "linhas": [("num", "2"), ("hs", "Cria a conta com *nome e e-mail*")]},
   {"dur": 3.0, "linhas": [("num", "3"), ("hs", "Usa *tudo* por 30 dias")]},
   {"dur": 3.6, "linhas": [("offer", NOTA)]}],
  "legenda": "Sem cartão, sem formulário gigante, sem ligação de vendedor. ✨"},

 {"id": "2027-01-04_c30-reels-objecoes", "data": "2027-01-04T20:00", "cenas": [
   {"dur": 2.6, "linhas": [("kick", "Teste grátis"), ("hm", "\"Precisa de cartão?\"")]},
   {"dur": 2.4, "linhas": [("h", "[Não.]")]},
   {"dur": 2.6, "linhas": [("hm", "\"É versão limitada?\"")]},
   {"dur": 2.4, "linhas": [("h", "[Não.]")]},
   {"dur": 2.6, "linhas": [("hm", "\"Cobra sozinho no fim?\"")]},
   {"dur": 2.4, "linhas": [("h", "[Também não.]")]},
   {"dur": 3.6, "linhas": [("offer", NOTA)]}],
  "legenda": "As três perguntas que mais chegam no nosso direct, respondidas em 15 segundos. 😄"},

 {"id": "2027-01-10_c30-reels-fevereiro", "data": "2027-01-10T18:30", "cenas": [
   {"dur": 2.8, "linhas": [("kick", "Imagina"), ("hm", "Chegar em *fevereiro*...")]},
   {"dur": 3.0, "linhas": [("hm", "Sabendo exatamente quanto *sobrou* em janeiro.")]},
   {"dur": 3.0, "linhas": [("hm", "Sem planilha. Sem *caderninho*.")]},
   {"dur": 3.0, "linhas": [("hs", "Começa hoje e *testa grátis* o mês inteiro.")]},
   {"dur": 3.6, "linhas": [("offer", NOTA)]}],
  "legenda": "Janeiro inteiro anotado, do primeiro ao último atendimento. E sem pagar nada por isso. 📊"},

 {"id": "2027-01-15_c30-reels-sem-pressao", "data": "2027-01-15T20:00", "cenas": [
   {"dur": 2.8, "linhas": [("hm", "A gente não quer que você assine *no impulso*.")]},
   {"dur": 3.0, "linhas": [("hm", "Quer que você veja o *resultado* primeiro.")]},
   {"dur": 3.0, "linhas": [("hs", "Por isso: *30 dias* grátis, sem cartão, com tudo liberado.")]},
   {"dur": 2.8, "linhas": [("h", "Fez sentido? *Assina*.")]},
   {"dur": 3.6, "linhas": [("offer", NOTA)]}],
  "legenda": "Sem pressão e sem letra miúda. Só um mês inteiro para você decidir. 💜"},
]

# ---------- STORIES (20, à tarde: horário que estava livre) ----------
STORIES = [
 {"id": "2026-12-18_c30-story-a", "data": "2026-12-18T10:30", "t": "oferta", "h": "Novidade *grande* chegando hoje no Lucra.", "sz": "s", "p": "Fica de olho no feed às 13h30. 👀"},
 {"id": "2026-12-18_c30-story-b", "data": "2026-12-18T16:00", "t": "gratis", "kick": "Post novo no feed", "h": "Agora você testa o Lucra *de graça*.", "p": "Corre lá no feed e toca no link da bio."},
 {"id": "2026-12-19_c30-story", "data": "2026-12-19T15:00", "t": "gratis", "tag": "Novidade", "h": "Lucra Studio *completo*, sem cartão.", "p": "Toca no link da bio."},
 {"id": "2026-12-20_c30-story", "data": "2026-12-20T16:30", "t": "pergunta", "kick": "Enquete", "h": "Você já *testou* um app de gestão antes?", "p": "Conta pra gente como foi. 💬"},
 {"id": "2026-12-21_c30-story", "data": "2026-12-21T15:30", "t": "oferta", "h": "Teste *antes*. Assine só se *fizer sentido*.", "sz": "s", "p": "30 dias grátis, sem cartão."},
 {"id": "2026-12-22_c30-story", "data": "2026-12-22T16:00", "t": "dica", "kick": "Teste grátis", "h": "Só *nome e e-mail*", "p": "Nenhum dado de cartão para começar."},
 {"id": "2026-12-23_c30-story", "data": "2026-12-23T15:00", "t": "lista", "h": "Nos *30 dias* você usa:", "itens": ["Agenda e link na bio", "Lembrete no WhatsApp", "Radar de retorno", "Lucro real", "Relatórios"]},
 {"id": "2026-12-26_c30-story", "data": "2026-12-26T17:00", "t": "dica", "kick": "Dúvida comum", "h": "Vai cobrar *sozinho* no fim?", "p": "Não. Só existe cobrança se você escolher um plano."},
 {"id": "2026-12-27_c30-story", "data": "2026-12-27T15:30", "t": "gratis", "kick": "Ainda não testou?", "h": "Organize o *fechamento* de dezembro.", "p": "Grátis, pelo link da bio."},
 {"id": "2026-12-28_c30-story", "data": "2026-12-28T16:30", "t": "pergunta", "kick": "Pergunta do dia", "h": "O que mais te *trava* na gestão do studio?", "p": "Agenda, dinheiro ou clientes sumidas? 💬"},
 {"id": "2026-12-29_c30-story", "data": "2026-12-29T15:00", "t": "oferta", "h": "Sem trava. *Tudo* liberado.", "sz": "m", "p": "O que você testa é o que você assina."},
 {"id": "2026-12-30_c30-story", "data": "2026-12-30T17:00", "t": "dica", "kick": "Para janeiro", "h": "Comece o ano *anotando tudo*", "p": "Teste o Lucra desde o dia 1 e feche janeiro com lucro real."},
 {"id": "2027-01-02_c30-story", "data": "2027-01-02T16:00", "t": "gratis", "kick": "2027 começou", "h": "Seu primeiro mês é *por nossa conta*.", "p": "Sem cartão de crédito."},
 {"id": "2027-01-03_c30-story", "data": "2027-01-03T17:30", "t": "dica", "kick": "Primeiro passo", "h": "Cadastre seus *serviços*", "p": "Preço e duração. Em minutos, seu link de agendamento fica pronto."},
 {"id": "2027-01-05_c30-story", "data": "2027-01-05T15:30", "t": "pergunta", "kick": "Enquete", "h": "Você sabe seu *lucro* de dezembro?", "p": "Sim, não ou mais ou menos? 💬"},
 {"id": "2027-01-06_c30-story", "data": "2027-01-06T16:30", "t": "oferta", "h": "Um mês inteiro para *decidir*.", "sz": "m", "p": "Com a sua agenda de verdade."},
 {"id": "2027-01-08_c30-story", "data": "2027-01-08T15:00", "t": "dica", "kick": "Dúvida comum", "h": "E se eu *não* assinar?", "p": "O acesso pausa e seus dados ficam salvos."},
 {"id": "2027-01-09_c30-story", "data": "2027-01-09T16:00", "t": "gratis", "kick": "Ainda dá tempo", "h": "Teste em *janeiro*, decida em fevereiro.", "p": "Link na bio."},
 {"id": "2027-01-11_c30-story", "data": "2027-01-11T17:00", "t": "lista", "h": "Quem testa *aproveita*:", "itens": ["Semana 1: monta a base", "Semana 2: usa a agenda", "Semana 3: traz quem sumiu", "Semana 4: vê o resultado"]},
 {"id": "2027-01-13_c30-story", "data": "2027-01-13T15:30", "t": "oferta", "h": "Sem cartão. Sem *pegadinha*.", "sz": "m", "p": "30 dias de Lucra completo."},
 {"id": "2027-01-14_c30-story", "data": "2027-01-14T16:30", "t": "dica", "kick": "Depois do teste", "h": "R$ 29,90 por mês, *sem fidelidade*", "sz": "s", "p": "Ou R$ 299 por ano, com 2 meses grátis."},
 {"id": "2027-01-17_c30-story", "data": "2027-01-17T15:00", "t": "gratis", "kick": "Bora testar?", "h": "Seu studio *organizado* em 30 dias.", "p": "Grátis e sem cartão, pelo link da bio."},
]

SAIDA = os.path.join(AQUI, 'midia')

def nomes_feed(p):
    n = len(p['slides'])
    return [p['id'] + (f'_{i}' if n > 1 else '') + '.jpg' for i in range(1, n + 1)]

async def gerar_artes(refazer=False):
    from playwright.async_api import async_playwright
    social.SAIDA = SAIDA
    existe = lambda n: os.path.exists(os.path.join(SAIDA, n))
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        pg = await b.new_page(viewport={'width': 1080, 'height': 1350})
        for p in FEED_POSTS:
            nomes = nomes_feed(p)
            if not refazer and all(existe(x) for x in nomes): continue
            for i, (s, nome) in enumerate(zip(p['slides'], nomes), 1):
                await pg.set_viewport_size({'width': 1080, 'height': 1350})
                await pg.set_content(doc(FEED, f'<div class="fr feed">{bg()}{feed_slide(s, i, len(nomes))}</div>'))
                await pg.wait_for_timeout(120)
                await pg.screenshot(path=os.path.join(SAIDA, nome), type='jpeg', quality=92)
            print('feed', p['id'])
        for s in STORIES:
            if not refazer and existe(s['id'] + '.jpg'): continue
            await pg.set_viewport_size({'width': 1080, 'height': 1920})
            await pg.set_content(doc(STORY, f'<div class="fr story">{bg(True)}{story_slide(s)}</div>'))
            await pg.wait_for_timeout(120)
            await pg.screenshot(path=os.path.join(SAIDA, s['id'] + '.jpg'), type='jpeg', quality=92)
            print('story', s['id'])
        for r in REELS:
            if not refazer and existe(r['id'] + '.mp4'): continue
            print('reels', r['id'], f"{await render_reels(pg, r, SAIDA):.1f}s")
        await b.close()

def agendar():
    import subprocess
    def dur(p):
        out = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', p],
                             capture_output=True, text=True, check=True).stdout
        return round(float(out), 1)
    iso = lambda d: d + ':00-03:00'
    leg = lambda p: p['legenda'] + RODAPE + TAGS
    novos = []
    for s in STORIES:
        novos.append({'id': s['id'], 'tipo': 'story', 'data_hora': iso(s['data']), 'imagens': [f"lucra/midia/{s['id']}.jpg"]})
    for p in FEED_POSTS:
        novos.append({'id': p['id'], 'tipo': 'feed', 'data_hora': iso(p['data']),
                      'imagens': [f'lucra/midia/{n}' for n in nomes_feed(p)], 'legenda': leg(p)})
    for r in REELS:
        novos.append({'id': r['id'], 'tipo': 'reels', 'data_hora': iso(r['data']), 'video': f"lucra/midia/{r['id']}.mp4",
                      'capa': f"lucra/midia/{r['id']}_capa.jpg", 'duracao_s': dur(os.path.join(SAIDA, r['id'] + '.mp4')),
                      'musica': MUSICA, 'legenda': leg(r)})
    destino = os.path.join(AQUI, 'posts.json')
    dados = json.load(open(destino, encoding='utf-8'))
    atuais = {p['id']: p for p in dados['posts']}
    for n in novos:
        for c in n.get('imagens', []) + [n.get('video'), n.get('capa')]:
            if c: assert os.path.exists(os.path.join(AQUI, '..', c)), c
        n['campanha'] = CAMPANHA
        velho = atuais.get(n['id'])
        if velho and velho.get('status') != 'pendente':
            continue  # já publicado: não mexe
        n['status'] = 'pendente'
        atuais[n['id']] = {**(velho or {}), **n}
    dados['posts'] = sorted(atuais.values(), key=lambda x: x['data_hora'])
    json.dump(dados, open(destino, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    from collections import Counter
    print('campanha na fila:', dict(Counter(n['tipo'] for n in novos)))

if __name__ == '__main__':
    a = sys.argv[1:]
    asyncio.run(gerar_artes(refazer='--refazer' in a))
    if '--artes' not in a:
        agendar()
