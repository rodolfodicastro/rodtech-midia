"""Motor de artes do Instagram @lucrastudio: feed (1080x1350), story (1080x1920) e Reels (vídeo 1080x1920).

Segue o manual da marca (repositório monanails, docs/marca): fundo claro, Fraunces nos títulos,
DM Sans no texto, lavanda como acento e menta só para o que sobra.

Uso: python3 lucra/social.py lucra/midia [ids...]
"""
import asyncio, base64, html, os, re, shutil, subprocess, sys, tempfile
from playwright.async_api import async_playwright

AQUI = os.path.dirname(os.path.abspath(__file__))
SAIDA = os.path.join(AQUI, 'midia')
def _ler(p): return open(os.path.join(AQUI, p), encoding='utf-8').read()
def _b64(p): return base64.b64encode(open(os.path.join(AQUI, p), 'rb').read()).decode()

LOGO = _ler('marca/lucra-horizontal-cor.svg')
LOGO_NEG = _ler('marca/lucra-horizontal-negativo.svg')
SIMB = _ler('marca/lucra-simbolo-cor.svg')
SIMB_BRANCO = _ler('marca/lucra-simbolo-mono-branco.svg')
# lua cheia: a meta batida (círculo menta inteiro)
LUA_CHEIA = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><circle cx="50" cy="50" r="48" fill="#7BD4B4"/></svg>'

FONTES = (f"@font-face{{font-family:Fraunces;src:url(data:font/ttf;base64,{_b64('fontes/Fraunces[SOFT,WONK,opsz,wght].ttf')})}}"
          f"@font-face{{font-family:DMSans;font-weight:400;src:url(data:font/ttf;base64,{_b64('fontes/DMSans-400.ttf')})}}"
          f"@font-face{{font-family:DMSans;font-weight:500;src:url(data:font/ttf;base64,{_b64('fontes/DMSans-500.ttf')})}}")

BASE = FONTES + """*{box-sizing:border-box}body{margin:0;background:#F4F2FE;font-family:DMSans,Arial,sans-serif}
.fr{position:relative;overflow:hidden;background:#F4F2FE;color:#1F2A44;display:flex;flex-direction:column}
.lua{position:absolute;opacity:.10}.lua svg{width:100%;height:100%;display:block}
.z{position:relative;z-index:1}
.logo svg{height:50px;width:auto;display:block}
.top{display:flex;justify-content:space-between;align-items:center}
.cnt{font-size:24px;font-weight:500;color:#7A7F92}
.kick{display:inline-block;font-weight:500;color:#7262E8;background:#fff;border:1.5px solid #DCD6FB;border-radius:999px}
.h{font-family:Fraunces;font-variation-settings:'opsz' 72,'wght' 350,'SOFT' 100,'WONK' 0;line-height:1.04;letter-spacing:-.015em;color:#1F2A44}
em{font-style:normal;color:#7262E8}
.ok{background:#7BD4B4;color:#1F2A44;border-radius:.18em;padding:0 .14em;box-decoration-break:clone;-webkit-box-decoration-break:clone}
.p{line-height:1.45;color:#4A5068}
.li{display:flex;gap:20px;align-items:center;color:#1F2A44;font-weight:500;background:#fff;border:1.5px solid #ECEAF4;border-radius:20px}
.li i{flex:none;width:16px;height:16px;border-radius:50%;background:#8B7CF6}
.li.m i{background:#7BD4B4}
.num{font-family:Fraunces;font-variation-settings:'opsz' 144,'wght' 300,'SOFT' 100,'WONK' 0;color:#8B7CF6;line-height:.9}
.offer{background:#1F2A44;color:#fff;border-radius:28px;display:flex;align-items:center;gap:30px}
.offer .s{flex:none}.offer .s svg{width:100%;height:100%;display:block}
.offer .t1{font-family:Fraunces;font-variation-settings:'opsz' 72,'wght' 350,'SOFT' 100,'WONK' 0;line-height:1.1}
.offer .t2{color:#C9C2F7;margin-top:6px}
.swipe{display:flex;align-items:center;gap:14px;font-size:26px;font-weight:500;color:#7262E8}
.bubble{background:#fff;border:1.5px solid #ECEAF4;border-radius:30px 30px 30px 8px;color:#1F2A44;box-shadow:0 10px 30px rgba(31,42,68,.06)}
.conta{background:#fff;border:1.5px solid #ECEAF4;border-radius:26px;overflow:hidden}
.conta .r{display:flex;justify-content:space-between;border-bottom:1.5px solid #ECEAF4}
.conta .r b{font-weight:500}
.conta .tot{background:#E6F7F0;font-weight:500}
.conta .tot b{font-family:Fraunces;font-variation-settings:'opsz' 72,'wght' 400,'SOFT' 100,'WONK' 0}
.preco{display:grid;grid-template-columns:1fr 1fr;gap:22px}
.preco .c{background:#fff;border:1.5px solid #ECEAF4;border-radius:26px;padding:38px 34px}
.preco .c.d{background:#1F2A44;color:#fff;border-color:#1F2A44}
.preco .v{font-family:Fraunces;font-variation-settings:'opsz' 72,'wght' 350,'SOFT' 100,'WONK' 0;font-size:84px;line-height:1;margin:16px 0 10px}
.preco .n{font-size:28px;color:#7A7F92}.preco .d .n{color:#C9C2F7}
.preco .tg{display:inline-block;background:#7BD4B4;color:#1F2A44;font-size:22px;font-weight:500;border-radius:999px;padding:6px 14px}
"""

FEED = """.feed{width:1080px;height:1350px;padding:76px 84px 76px;justify-content:space-between}
.feed .h{font-size:92px}.feed .h.m{font-size:80px}.feed .h.s{font-size:66px}
.feed .p{font-size:35px}.feed .li{font-size:32px;padding:22px 26px}
.feed .kick{font-size:26px;padding:10px 22px}
.feed .num{font-size:190px}
.feed .offer{padding:30px 36px}.feed .offer .s{width:84px;height:84px}.feed .offer .t1{font-size:40px}.feed .offer .t2{font-size:26px}
.feed .bubble{font-size:33px;line-height:1.45;padding:30px 34px}
.feed .conta .r{font-size:32px;padding:24px 30px}
"""

STORY = """.story{width:1080px;height:1920px;padding:230px 84px 330px;justify-content:space-between}
.story .h{font-size:104px}.story .h.m{font-size:90px}.story .h.s{font-size:76px}
.story .p{font-size:40px}.story .li{font-size:36px;padding:24px 28px}
.story .kick{font-size:28px;padding:12px 24px}
.story .offer{padding:36px 40px}.story .offer .s{width:96px;height:96px}.story .offer .t1{font-size:46px}.story .offer .t2{font-size:30px}
.story .logo svg{height:58px}
.story .tag{font-size:28px;font-weight:500;color:#7A7F92}
"""

def e(s):
    s = html.escape(s).replace("\n", "<br>")
    s = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", s)
    return re.sub(r"\[([^\]]+)\]", r'<span class="ok">\1</span>', s)

def offer(nota="R$ 29,90/mês · sem fidelidade"):
    return (f'<div class="z offer"><div class="s">{SIMB}</div><div><div class="t1">Link na bio · lucrastudio.com.br</div>'
            f'<div class="t2">{e(nota)}</div></div></div>')

def bg(story=False):
    if story:
        return f'<div class="lua" style="width:1300px;height:1300px;right:-560px;bottom:-380px">{SIMB}</div>'
    return f'<div class="lua" style="width:1000px;height:1000px;right:-470px;bottom:-330px">{SIMB}</div>'

def h(text, size=''):
    return f'<div class="h {size}">{e(text)}</div>'

def kick(t):
    return f'<span class="kick">{e(t)}</span>'

# ---------------- FEED ----------------
def slide_feed(s, i, n):
    t = s['t']
    cnt = f'<div class="cnt">{i}/{n}</div>' if n > 1 else ''
    top = f'<div class="z top"><div class="logo">{LOGO}</div>{cnt}</div>'
    if t == 'capa':
        mid = (f'<div class="z">{kick(s["kick"])}'
               f'<div style="margin:34px 0 28px">{h(s["h"], s.get("sz", ""))}</div>'
               f'<div class="p">{e(s.get("p", ""))}</div></div>')
        return top + mid + '<div class="z swipe">Arraste para o lado <span style="font-size:36px">→</span></div>'
    if t == 'passo':
        mid = (f'<div class="z"><div class="num">{e(s["n"])}</div>'
               f'<div style="margin:22px 0 26px">{h(s["h"], s.get("sz", "s"))}</div>'
               f'<div class="p">{e(s["p"])}</div></div>')
        return top + mid + '<div></div>'
    if t == 'lista':
        lis = ''.join(f'<div class="li"><i></i>{e(x)}</div>' for x in s['itens'])
        mid = (f'<div class="z">{h(s["h"], s.get("sz", "s"))}'
               f'<div style="display:flex;flex-direction:column;gap:16px;margin-top:40px">{lis}</div></div>')
        return top + mid + '<div></div>'
    if t == 'msg':
        mid = (f'<div class="z">{h(s["h"], s.get("sz", "s"))}'
               f'<div class="bubble" style="margin-top:40px">{e(s["msg"])}</div>'
               f'<div class="p" style="margin-top:24px;font-size:26px;color:#7A7F92">{e(s.get("obs", ""))}</div></div>')
        return top + mid + '<div></div>'
    if t == 'conta':
        rows = ''.join(f'<div class="r"><span>{e(a)}</span><b>{e(b)}</b></div>' for a, b in s['linhas'])
        a, b = s['total']
        rows += f'<div class="r tot"><span>{e(a)}</span><b>{e(b)}</b></div>'
        mid = (f'<div class="z">{h(s["h"], s.get("sz", "s"))}<div class="conta" style="margin-top:40px">{rows}</div>'
               f'<div class="p" style="margin-top:20px;font-size:26px;color:#7A7F92">{e(s.get("obs", ""))}</div></div>')
        return top + mid + '<div></div>'
    if t == 'preco':
        mid = ('<div class="z">' + h('Dois jeitos de *assinar*', 's') + '<div class="preco" style="margin-top:44px">'
               '<div class="c"><div class="n">Mensal</div><div class="v">R$ 29,90</div><div class="n">por mês, sem fidelidade</div></div>'
               '<div class="c d"><div class="n">Anual</div><div class="v">R$ 299</div><div class="n" style="margin-bottom:16px">por ano</div>'
               '<span class="tg">2 meses grátis</span></div></div>'
               '<div class="p" style="margin-top:30px">Cancele quando quiser, direto pelo app.</div></div>')
        return top + mid + '<div></div>'
    if t == 'frase':
        mid = (f'<div class="z">{kick(s["kick"]) if s.get("kick") else ""}'
               f'<div style="margin:34px 0 28px">{h(s["h"], s.get("sz", ""))}</div>'
               f'<div class="p">{e(s.get("p", ""))}</div></div>')
        return top + mid + (offer() if s.get('oferta', True) else '<div></div>')
    if t == 'festa':
        mid = (f'<div class="z" style="text-align:center"><div style="width:200px;height:200px;margin:0 auto 56px">{LUA_CHEIA}</div>'
               f'{h(s["h"], s.get("sz", ""))}<div class="p" style="margin-top:34px">{e(s.get("p", ""))}</div></div>')
        return f'<div class="z top" style="justify-content:center"><div class="logo">{LOGO}</div></div>' + mid + '<div></div>'
    if t == 'cta':
        mid = f'<div class="z">{h(s["h"], s.get("sz", "s"))}<div class="p" style="margin-top:28px">{e(s.get("p", ""))}</div></div>'
        return top + mid + offer()
    raise ValueError(t)

# ---------------- STORY ----------------
def slide_story(s):
    t = s['t']
    top = f'<div class="z top"><div class="logo">{LOGO}</div><div class="tag">{e(s.get("tag", ""))}</div></div>'
    rod = '<div class="z p" style="font-size:30px;color:#7A7F92">@lucrastudio</div>'
    if t == 'dica':
        mid = (f'<div class="z">{kick(s.get("kick", "Dica de gestão"))}'
               f'<div style="margin:40px 0 34px">{h(s["h"], s.get("sz", "m"))}</div><div class="p">{e(s["p"])}</div></div>')
        return top + mid + rod
    if t == 'pergunta':
        mid = (f'<div class="z">{kick(s.get("kick", "Pergunta do dia"))}'
               f'<div style="margin:40px 0 34px">{h(s["h"], s.get("sz", "m"))}</div><div class="p">{e(s.get("p", ""))}</div></div>')
        bot = ('<div class="z" style="background:#fff;border:2px dashed #C9C2F7;border-radius:28px;padding:34px;'
               'font-size:34px;font-weight:500;color:#7262E8;text-align:center">Responda esta story 💬</div>')
        return top + mid + bot
    if t == 'lista':
        lis = ''.join(f'<div class="li"><i></i>{e(x)}</div>' for x in s['itens'])
        mid = f'<div class="z">{h(s["h"], s.get("sz", "s"))}<div style="display:flex;flex-direction:column;gap:18px;margin-top:46px">{lis}</div></div>'
        return top + mid + rod
    if t == 'oferta':
        mid = f'<div class="z">{h(s["h"], s.get("sz", "m"))}<div class="p" style="margin-top:34px">{e(s.get("p", ""))}</div></div>'
        return top + mid + offer()
    if t == 'novo':
        img = os.path.join(SAIDA, s['ref'] + ('_capa.jpg' if s['reels'] else ('_1.jpg' if os.path.exists(os.path.join(SAIDA, s['ref'] + '_1.jpg')) else '.jpg')))
        b64 = base64.b64encode(open(img, 'rb').read()).decode()
        w = 470 if s['reels'] else 700
        mid = (f'<div class="z" style="text-align:center">{kick("Hoje no perfil")}'
               f'<div style="margin:36px 0 44px">{h(s["h"], "m")}</div>'
               f'<img src="data:image/jpeg;base64,{b64}" style="width:{w}px;border-radius:34px;box-shadow:0 30px 70px rgba(31,42,68,.18);display:block;margin:0 auto"></div>')
        return top + mid + f'<div class="z p" style="text-align:center;font-size:32px">{e(s["p"])}</div>'
    if t == 'festa':
        mid = (f'<div class="z" style="text-align:center"><div style="width:240px;height:240px;margin:0 auto 64px">{LUA_CHEIA}</div>'
               f'{h(s["h"], s.get("sz", "m"))}<div class="p" style="margin-top:40px">{e(s.get("p", ""))}</div></div>')
        return f'<div class="z top" style="justify-content:center"><div class="logo">{LOGO}</div></div>' + mid + '<div></div>'
    raise ValueError(t)

# ---------------- REELS ----------------
REELS_CSS = """.rl{width:1080px;height:1920px;position:relative;overflow:hidden;background:#F4F2FE;color:#1F2A44}
.sc{position:absolute;inset:0;padding:320px 90px 420px;display:flex;flex-direction:column;justify-content:center;opacity:0;animation:cena var(--d) linear var(--s) both}
.sc .ln{opacity:0;animation:sobe .6s cubic-bezier(.2,.8,.2,1) both}
.sc .h{font-size:140px}.sc .h.m{font-size:112px}.sc .h.s{font-size:92px}
.sc .p{font-size:48px}
.sc .li{font-size:46px;padding:28px 32px}
.sc .kick{font-size:32px;padding:12px 26px}
.sc .offer{padding:40px 44px}.sc .offer .s{width:110px;height:110px}.sc .offer .t1{font-size:50px}.sc .offer .t2{font-size:34px}
.bar{position:absolute;left:90px;right:90px;top:200px;height:6px;border-radius:6px;background:#E4E0FA;overflow:hidden}
.bar i{display:block;height:100%;background:#8B7CF6;transform-origin:left;animation:barra var(--tot) linear 0s both}
.rlogo{position:absolute;left:90px;top:244px}.rlogo svg{height:62px;width:auto}
.rlua{position:absolute;width:1400px;height:1400px;right:-620px;bottom:-420px;opacity:.10;animation:flut var(--tot) ease-in-out 0s both}
.rlua svg{width:100%;height:100%}
@keyframes cena{0%{opacity:0;transform:scale(1.03)}4%{opacity:1;transform:scale(1)}95%{opacity:1}100%{opacity:0}}
@keyframes sobe{from{opacity:0;transform:translateY(50px)}to{opacity:1;transform:none}}
@keyframes barra{from{transform:scaleX(0)}to{transform:scaleX(1)}}
@keyframes flut{from{transform:translateY(120px) rotate(-4deg)}to{transform:translateY(-60px) rotate(3deg)}}
"""

def cena_html(c):
    partes = []
    for k, (tipo, val) in enumerate(c['linhas']):
        delay = f'calc(var(--s) + {0.05 + k * 0.28:.2f}s)'
        if tipo == 'kick':
            el = f'<div>{kick(val)}</div>'
        elif tipo in ('h', 'hm', 'hs'):
            el = h(val, {'h': '', 'hm': 'm', 'hs': 's'}[tipo])
        elif tipo == 'p':
            el = f'<div class="p">{e(val)}</div>'
        elif tipo == 'li':
            el = f'<div class="li"><i></i>{e(val)}</div>'
        elif tipo == 'lim':
            el = f'<div class="li m" style="background:#E6F7F0;border-color:#BFE9D8"><i></i>{e(val)}</div>'
        elif tipo == 'num':
            el = f'<div class="num" style="font-size:280px">{e(val)}</div>'
        elif tipo == 'offer':
            el = offer(val)
        else:
            raise ValueError(tipo)
        partes.append(f'<div class="ln" style="animation-delay:{delay};margin-bottom:30px">{el}</div>')
    return ''.join(partes)

def reels_html(r):
    t = 0.0; cenas = []
    for c in r['cenas']:
        d = c.get('dur', 3.0)
        cenas.append(f'<div class="sc" style="--s:{t:.2f}s;--d:{d:.2f}s">{cena_html(c)}</div>')
        t += d
    corpo = (f'<div class="rl" style="--tot:{t:.2f}s"><div class="rlua">{SIMB}</div>'
             f'<div class="bar"><i></i></div><div class="rlogo">{LOGO}</div>{"".join(cenas)}</div>')
    return corpo, t

def doc(css, body):
    return f"<html><head><meta charset=utf-8><style>{BASE}{css}</style></head><body>{body}</body></html>"

async def render_reels(pg, r, saida, fps=30):
    corpo, tot = reels_html(r)
    await pg.set_viewport_size({'width': 1080, 'height': 1920})
    await pg.set_content(doc(REELS_CSS, corpo))
    await pg.wait_for_timeout(300)
    await pg.evaluate("document.getAnimations().forEach(a=>a.pause())")
    tmp = tempfile.mkdtemp()
    n = int(tot * fps)
    for f in range(n):
        await pg.evaluate(f"document.getAnimations().forEach(a=>{{a.currentTime={f * 1000 / fps}}})")
        await pg.screenshot(path=f'{tmp}/{f:05d}.jpg', type='jpeg', quality=92)
    shutil.copy(f'{tmp}/{min(n - 1, int(fps * 1.6)):05d}.jpg', os.path.join(saida, r['id'] + '_capa.jpg'))
    mp4 = os.path.join(saida, r['id'] + '.mp4')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(fps), '-i', f'{tmp}/%05d.jpg',
                    '-f', 'lavfi', '-i', 'anullsrc=channel_layout=stereo:sample_rate=44100',
                    '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p', '-profile:v', 'high',
                    '-c:a', 'aac', '-b:a', '128k', '-shortest', '-movflags', '+faststart', mp4], check=True)
    shutil.rmtree(tmp)
    return tot

async def main():
    sys.path.insert(0, AQUI)
    from conteudo import FEED_POSTS, STORIES, REELS
    global SAIDA
    saida = sys.argv[1]; so = set(sys.argv[2:]); SAIDA = saida
    os.makedirs(saida, exist_ok=True)
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        pg = await b.new_page(viewport={'width': 1080, 'height': 1350})
        for p in FEED_POSTS:
            if so and p['id'] not in so: continue
            n = len(p['slides'])
            for i, s in enumerate(p['slides'], 1):
                body = f'<div class="fr feed">{bg()}{slide_feed(s, i, n)}</div>'
                await pg.set_viewport_size({'width': 1080, 'height': 1350})
                await pg.set_content(doc(FEED, body)); await pg.wait_for_timeout(120)
                nome = p['id'] + (f'_{i}' if n > 1 else '') + '.jpg'
                await pg.screenshot(path=os.path.join(saida, nome), type='jpeg', quality=92)
        for r in REELS:
            if so and r['id'] not in so: continue
            tot = await render_reels(pg, r, saida)
            print(f"reels {r['id']}: {tot:.1f}s")
        for s in STORIES:
            if so and s['id'] not in so: continue
            body = f'<div class="fr story">{bg(True)}{slide_story(s)}</div>'
            await pg.set_viewport_size({'width': 1080, 'height': 1920})
            await pg.set_content(doc(STORY, body)); await pg.wait_for_timeout(120)
            await pg.screenshot(path=os.path.join(saida, s['id'] + '.jpg'), type='jpeg', quality=92)
        await b.close()

if __name__ == '__main__':
    asyncio.run(main())
