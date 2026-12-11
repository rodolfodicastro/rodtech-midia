"""Motor de artes do Instagram @rodtech.ti: feed (1080x1350) e story (1080x1920).

Mesmo visual dos posts atuais: fundo grafite, verde-limão de acento, Plus Jakarta Sans nos títulos
e Inter no texto. O conteúdo fica em rodtech/conteudo.py.

Uso: python3 rodtech/social.py midia [ids...]
Depois: python3 rodtech/montar_novos.py (acrescenta ao posts.json da raiz)
"""
import asyncio, base64, html, os, re, sys
from playwright.async_api import async_playwright

AQUI = os.path.dirname(os.path.abspath(__file__))
def _ler(p): return open(os.path.join(AQUI, p), encoding='utf-8').read()
def _b64(p): return base64.b64encode(open(os.path.join(AQUI, p), 'rb').read()).decode()

LOGO = _ler('marca/rodtech-horizontal-fundo-escuro.svg')
SIMB = _ler('marca/rodtech-simbolo-1cor-branco.svg')
LIME = '#C8F135'
WHATS = '(81) 99733-4571'

FONTES = ''.join(f"@font-face{{font-family:Jakarta;font-weight:{w};src:url(data:font/woff2;base64,{_b64(f'fontes/plus-jakarta-sans-latin-{w}-normal.woff2')})}}"
                 for w in (500, 700, 800))

BASE = FONTES + """*{box-sizing:border-box}body{margin:0;background:#16191E;font-family:Inter,Arial,sans-serif}
.fr{position:relative;overflow:hidden;background:#16191E;color:#fff;display:flex;flex-direction:column}
.glow{position:absolute;right:-300px;top:-380px;width:1000px;height:1000px;border-radius:50%;background:radial-gradient(closest-side,rgba(200,241,53,.10),rgba(200,241,53,0))}
.dots{position:absolute;inset:0;background-image:radial-gradient(rgba(255,255,255,.05) 1.5px,transparent 1.6px);background-size:44px 44px;
 -webkit-mask-image:linear-gradient(180deg,#000 0%,transparent 45%)}
.wm{position:absolute;opacity:.045}.wm svg{width:100%;height:100%;display:block}
.z{position:relative;z-index:1}
.brand .logo svg{height:92px;width:auto;display:block}
.brand .tg{font-size:17px;letter-spacing:5px;color:#8A919E;margin-top:14px;font-weight:500}
.top{display:flex;justify-content:space-between;align-items:flex-start}
.cnt{font-size:24px;font-weight:600;color:#A7ADB8;border:2px solid #2C313A;border-radius:999px;padding:10px 20px;letter-spacing:2px}
.kick{display:inline-flex;align-items:center;gap:16px;font-weight:600;letter-spacing:4px;text-transform:uppercase;color:#D7DBE2;background:#22262D;border:2px solid #2C313A;border-radius:999px}
.kick:before{content:'';width:14px;height:14px;border-radius:50%;background:#C8F135}
.h{font-family:Jakarta,Inter,sans-serif;font-weight:700;line-height:1.08;letter-spacing:-1.5px;color:#fff}
em{font-style:normal;color:#C8F135}
.bar{width:120px;height:9px;border-radius:9px;background:#C8F135}
.p{line-height:1.45;color:#C4C9D2}
.li{display:flex;gap:20px;align-items:center;color:#fff;font-weight:500;background:#1D2127;border:2px solid #2A2F37;border-radius:18px}
.li i{flex:none;width:14px;height:14px;border-radius:50%;background:#C8F135}
.num{display:inline-flex;align-items:center;justify-content:center;background:#C8F135;color:#16191E;font-family:Jakarta;font-weight:800;border-radius:22px}
.foot{display:flex;justify-content:space-between;align-items:center;border-top:2px solid #2A2F37}
.pill{display:inline-flex;align-items:center;gap:14px;background:#C8F135;color:#16191E;font-weight:600;border-radius:999px}
.handle{font-weight:600;color:#fff}
.small{font-size:20px;letter-spacing:3px;color:#8A919E;text-transform:uppercase;font-weight:500}
.wa{font-family:Jakarta;font-weight:700;color:#fff}
"""

FEED = """.feed{width:1080px;height:1350px;padding:84px 88px 70px;justify-content:space-between}
.feed .h{font-size:84px}.feed .h.m{font-size:72px}.feed .h.s{font-size:62px}
.feed .p{font-size:36px}.feed .kick{font-size:24px;padding:14px 26px}
.feed .li{font-size:32px;padding:22px 26px}
.feed .num{width:120px;height:120px;font-size:64px}
.feed .foot{padding-top:30px}.feed .pill{font-size:26px;padding:18px 30px}.feed .handle{font-size:28px}.feed .wa{font-size:44px}
"""

STORY = """.story{width:1080px;height:1920px;padding:220px 88px 300px;justify-content:space-between}
.story .h{font-size:96px}.story .h.m{font-size:84px}.story .h.s{font-size:72px}
.story .p{font-size:40px}.story .kick{font-size:26px;padding:14px 26px}
.story .li{font-size:36px;padding:24px 28px}
.story .foot{padding-top:34px}.story .handle{font-size:32px}.story .wa{font-size:52px}
.resp{border:3px dashed rgba(200,241,53,.5);border-radius:28px;padding:34px;font-size:34px;font-weight:600;color:#C8F135;text-align:center}
"""

def e(s):
    s = html.escape(s).replace("\n", "<br>")
    return re.sub(r"\*([^*]+)\*", r"<em>\1</em>", s)

def h(t, sz=''): return f'<div class="h {sz}">{e(t)}</div>'
def kick(t): return f'<span class="kick">{e(t)}</span>'
def brand(): return f'<div class="brand"><div class="logo">{LOGO}</div><div class="tg">TECNOLOGIA A SEU ALCANCE</div></div>'

def bg(story=False):
    w = 1100 if story else 900
    pos = 'right:-330px;bottom:-260px' if story else 'right:-300px;bottom:-280px'
    return f'<div class="glow"></div><div class="dots"></div><div class="wm" style="width:{w}px;height:{w}px;{pos}">{SIMB}</div>'

def rod_swipe():
    return '<div class="z foot"><span class="pill">Arrasta para o lado <span style="font-size:30px">→</span></span><span class="handle">@rodtech.ti</span></div>'

def rod_padrao():
    return '<div class="z foot"><span class="small">Rodtech · TI para empresas</span><span class="handle">@rodtech.ti</span></div>'

def rod_whats():
    return (f'<div class="z foot"><div><div class="small" style="margin-bottom:8px">Chame no WhatsApp</div><div class="wa">{WHATS}</div></div>'
            '<div style="text-align:right"><div class="handle">@rodtech.ti</div><div class="small" style="font-size:16px;letter-spacing:1px;margin-top:6px;text-transform:none">Recife-PE · Empresas</div></div></div>')

def slide_feed(s, i, n):
    t = s['t']
    cnt = f'<div class="cnt">{i:02d} / {n:02d}</div>' if n > 1 else ''
    top = f'<div class="z top">{brand()}{cnt}</div>'
    if t == 'capa':
        mid = (f'<div class="z">{kick(s["kick"])}<div style="margin:36px 0 34px">{h(s["h"], s.get("sz", ""))}</div>'
               f'<div class="bar"></div><div class="p" style="margin-top:36px">{e(s.get("p", ""))}</div></div>')
        return top + mid + rod_swipe()
    if t == 'passo':
        mid = (f'<div class="z"><div class="num">{e(s["n"])}</div><div style="margin:40px 0 30px">{h(s["h"], s.get("sz", "s"))}</div>'
               f'<div class="p">{e(s["p"])}</div></div>')
        return top + mid + rod_padrao()
    if t == 'lista':
        lis = ''.join(f'<div class="li"><i></i>{e(x)}</div>' for x in s['itens'])
        mid = (f'<div class="z">{kick(s["kick"]) + "<div style=height:34px></div>" if s.get("kick") else ""}{h(s["h"], s.get("sz", "s"))}'
               f'<div class="p" style="margin:24px 0 34px">{e(s.get("p", ""))}</div>'
               f'<div style="display:flex;flex-direction:column;gap:16px">{lis}</div></div>')
        return top + mid + (rod_whats() if s.get('whats', True) and n == 1 else rod_padrao())
    if t == 'frase':
        mid = (f'<div class="z">{kick(s["kick"]) if s.get("kick") else ""}<div style="margin:36px 0 34px">{h(s["h"], s.get("sz", ""))}</div>'
               f'<div class="bar"></div><div class="p" style="margin-top:36px">{e(s.get("p", ""))}</div></div>')
        return top + mid + rod_whats()
    if t == 'cta':
        mid = (f'<div class="z">{kick(s.get("kick", "Fale com a Rodtech"))}<div style="margin:36px 0 34px">{h(s["h"], s.get("sz", "m"))}</div>'
               f'<div class="bar"></div><div class="p" style="margin-top:36px">{e(s.get("p", ""))}</div></div>')
        return top + mid + rod_whats()
    if t == 'festa':
        mid = (f'<div class="z" style="text-align:center"><div style="width:230px;height:230px;margin:0 auto 60px">{_ler("marca/rodtech-simbolo-fundo-escuro.svg")}</div>'
               f'{h(s["h"], s.get("sz", ""))}<div class="bar" style="margin:40px auto 0"></div>'
               f'<div class="p" style="margin-top:40px">{e(s.get("p", ""))}</div></div>')
        return f'<div class="z top" style="justify-content:center">{brand()}</div>' + mid + rod_padrao()
    raise ValueError(t)

def slide_story(s):
    t = s['t']
    top = f'<div class="z top">{brand()}</div>'
    rod = '<div class="z foot"><span class="small">Rodtech · TI para empresas</span><span class="handle">@rodtech.ti</span></div>'
    if t == 'dica':
        mid = (f'<div class="z">{kick(s.get("kick", "Dica de TI"))}<div style="margin:40px 0 36px">{h(s["h"], s.get("sz", "m"))}</div>'
               f'<div class="bar"></div><div class="p" style="margin-top:40px">{e(s["p"])}</div></div>')
        return top + mid + rod
    if t == 'pergunta':
        mid = (f'<div class="z">{kick(s.get("kick", "Pergunta do dia"))}<div style="margin:40px 0 36px">{h(s["h"], s.get("sz", "m"))}</div>'
               f'<div class="p">{e(s.get("p", ""))}</div></div>')
        return top + mid + '<div class="z resp">Responda esta story 💬</div>'
    if t == 'lista':
        lis = ''.join(f'<div class="li"><i></i>{e(x)}</div>' for x in s['itens'])
        mid = f'<div class="z">{h(s["h"], s.get("sz", "s"))}<div style="display:flex;flex-direction:column;gap:18px;margin-top:46px">{lis}</div></div>'
        return top + mid + rod
    if t == 'contato':
        mid = (f'<div class="z">{kick(s.get("kick", "Fale com a Rodtech"))}<div style="margin:40px 0 36px">{h(s["h"], s.get("sz", "m"))}</div>'
               f'<div class="bar"></div><div class="p" style="margin-top:40px">{e(s.get("p", ""))}</div></div>')
        return top + mid + rod_whats()
    raise ValueError(t)

def doc(css, body):
    return f"<html><head><meta charset=utf-8><style>{BASE}{css}</style></head><body>{body}</body></html>"

async def main():
    sys.path.insert(0, AQUI)
    from conteudo import FEED_POSTS, STORIES
    saida = sys.argv[1]; so = set(sys.argv[2:])
    os.makedirs(saida, exist_ok=True)
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        pg = await b.new_page(viewport={'width': 1080, 'height': 1350})
        for p in FEED_POSTS:
            if so and p['id'] not in so: continue
            n = len(p['slides'])
            for i, s in enumerate(p['slides'], 1):
                await pg.set_viewport_size({'width': 1080, 'height': 1350})
                await pg.set_content(doc(FEED, f'<div class="fr feed">{bg()}{slide_feed(s, i, n)}</div>'))
                await pg.evaluate("document.fonts.ready"); await pg.wait_for_timeout(120)
                await pg.screenshot(path=os.path.join(saida, p['id'] + (f'_{i}' if n > 1 else '') + '.jpg'), type='jpeg', quality=92)
        for s in STORIES:
            if so and s['id'] not in so: continue
            await pg.set_viewport_size({'width': 1080, 'height': 1920})
            await pg.set_content(doc(STORY, f'<div class="fr story">{bg(True)}{slide_story(s)}</div>'))
            await pg.evaluate("document.fonts.ready"); await pg.wait_for_timeout(120)
            await pg.screenshot(path=os.path.join(saida, s['id'] + '.jpg'), type='jpeg', quality=92)
        await b.close()

if __name__ == '__main__':
    asyncio.run(main())
