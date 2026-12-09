"""Motor de artes do Instagram @appgymflow: feed (1080x1350), story (1080x1920) e Reels (vídeo 1080x1920).

Uso: python3 social.py <saida_dir> [ids...]
Lê o conteúdo de conteudo.py.
"""
import asyncio, html, os, re, shutil, subprocess, sys, tempfile
from playwright.async_api import async_playwright

AQUI = os.path.dirname(os.path.abspath(__file__))
LOGO = open(os.path.join(AQUI, 'logo-horizontal-para-fundo-escuro.svg')).read()
SYM = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="#a3e635" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M22 12h-4l-3 9L9 3l-3 9H2"/></svg>'
LIME = '#a3e635'

BASE = """*{box-sizing:border-box}body{margin:0;font-family:Inter,Arial,sans-serif;background:#020617}
.fr{position:relative;overflow:hidden;background:#020617;color:#fff;display:flex;flex-direction:column}
.glow{position:absolute;right:-260px;top:-260px;width:820px;height:820px;border-radius:50%;background:radial-gradient(closest-side,rgba(163,230,53,.16),rgba(163,230,53,0))}
.glow2{position:absolute;left:-300px;bottom:-300px;width:760px;height:760px;border-radius:50%;background:radial-gradient(closest-side,rgba(163,230,53,.09),rgba(163,230,53,0))}
.pulse{position:absolute;left:-40px;right:-40px;opacity:.06}.pulse svg{width:100%;height:auto}
.z{position:relative;z-index:1}
.logo svg{height:60px;width:auto;display:block}
.top{display:flex;justify-content:space-between;align-items:center}
.cnt{font-size:24px;font-weight:700;color:#64748b;letter-spacing:2px}
.kick{display:inline-block;font-size:24px;font-weight:800;letter-spacing:3px;text-transform:uppercase;color:#a3e635;border:2px solid rgba(163,230,53,.4);background:rgba(163,230,53,.08);border-radius:999px;padding:10px 22px}
.h{font-weight:900;font-style:italic;line-height:1.0;letter-spacing:-3px;text-transform:uppercase}
em{font-style:inherit;color:#a3e635}
.p{line-height:1.42;color:#cbd5e1}
.li{display:flex;gap:18px;align-items:center;color:#fff;font-weight:600;background:#0f172a;border:2px solid #1e293b;border-radius:18px}
.li i{flex:none;width:16px;height:16px;border-radius:50%;background:#a3e635}
.num{font-weight:900;font-style:italic;color:#a3e635;line-height:.9;letter-spacing:-4px}
.offer{background:#a3e635;color:#020617;border-radius:28px;display:flex;flex-direction:column;gap:8px}
.offer .big{font-weight:900;font-style:italic;text-transform:uppercase;line-height:1;letter-spacing:-1.5px}
.offer .big2{font-weight:900;font-style:italic;text-transform:uppercase;line-height:1.05;letter-spacing:-1px}
.offer .small{font-weight:600;margin-top:8px;color:#1a2e05}
.offer .row{display:flex;justify-content:space-between;align-items:flex-end;gap:20px}
.offer .url{font-weight:900;white-space:nowrap}
.swipe{display:flex;align-items:center;gap:14px;font-size:26px;font-weight:800;text-transform:uppercase;letter-spacing:2px;color:#a3e635}
.bubble{background:#0f2a1a;border:2px solid #1f4d2e;border-radius:28px 28px 28px 6px;color:#e2f7e9}
.cmp{display:grid;grid-template-columns:1.1fr 1fr 1fr;border-radius:22px;overflow:hidden;border:2px solid #1e293b}
.cmp div{padding:22px 22px;font-size:27px;border-bottom:2px solid #1e293b;line-height:1.25}
.cmp .hd{font-weight:900;font-style:italic;text-transform:uppercase;font-size:26px;letter-spacing:1px}
.cmp .a{background:#0b1220;color:#94a3b8}.cmp .b{background:rgba(163,230,53,.1);color:#fff;font-weight:700}
.cmp .t{background:#0f172a;color:#fff;font-weight:700}
"""

FEED = """.feed{width:1080px;height:1350px;padding:76px 84px 76px;justify-content:space-between}
.feed .h{font-size:96px}.feed .h.m{font-size:78px}.feed .h.s{font-size:64px}
.feed .p{font-size:36px}.feed .li{font-size:31px;padding:20px 24px}
.feed .num{font-size:200px}
.feed .offer{padding:32px 36px}.feed .offer .big{font-size:62px}.feed .offer .big2{font-size:42px}
.feed .offer .small{font-size:24px}.feed .offer .url{font-size:28px}
.feed .bubble{font-size:33px;line-height:1.45;padding:30px 34px}
"""

STORY = """.story{width:1080px;height:1920px;padding:230px 84px 330px;justify-content:space-between}
.story .h{font-size:108px}.story .h.m{font-size:90px}.story .h.s{font-size:74px}
.story .p{font-size:40px}.story .li{font-size:34px;padding:22px 26px}
.story .offer{padding:40px 42px}.story .offer .big{font-size:74px}.story .offer .big2{font-size:50px}
.story .offer .small{font-size:28px}.story .offer .url{font-size:32px}
.story .logo svg{height:70px}
.story .tag{font-size:30px;font-weight:800;letter-spacing:3px;text-transform:uppercase;color:#64748b}
"""

def e(s):
    s = html.escape(s).replace("\n", "<br>")
    return re.sub(r"\*([^*]+)\*", r"<em>\1</em>", s)

def offer(note="Teste com o plano Gestão. Catraca não inclusa no teste.", url="Link na bio"):
    return (f'<div class="z offer"><div class="big">14 dias grátis</div><div class="big2">Sem cartão de crédito</div>'
            f'<div class="row"><div class="small">{e(note)}</div><div class="url">{e(url)}</div></div></div>')

def bg(pulse_bottom=300):
    return f'<div class="glow"></div><div class="glow2"></div><div class="pulse" style="bottom:{pulse_bottom}px">{SYM}</div>'

def h(text, size=''):
    return f'<div class="h {size}">{e(text)}</div>'

# ---------------- FEED ----------------
def slide_feed(s, i, n):
    t = s['t']
    cnt = f'<div class="cnt">{i}/{n}</div>' if n > 1 else ''
    top = f'<div class="z top"><div class="logo">{LOGO}</div>{cnt}</div>'
    if t == 'capa':
        mid = (f'<div class="z"><span class="kick">{e(s["kick"])}</span>'
               f'<div style="margin:34px 0 30px">{h(s["h"], s.get("sz", ""))}</div>'
               f'<div class="p">{e(s.get("p", ""))}</div></div>')
        bot = '<div class="z swipe">Arrasta para o lado <span style="font-size:40px">→</span></div>'
        return top + mid + bot
    if t == 'passo':
        mid = (f'<div class="z"><div class="num">{e(s["n"])}</div>'
               f'<div style="margin:18px 0 28px">{h(s["h"], s.get("sz", "s"))}</div>'
               f'<div class="p">{e(s["p"])}</div></div>')
        return top + mid + '<div></div>'
    if t == 'lista':
        lis = ''.join(f'<div class="li"><i></i>{e(x)}</div>' for x in s['itens'])
        mid = (f'<div class="z">{h(s["h"], s.get("sz", "s"))}'
               f'<div class="p" style="margin:22px 0 30px">{e(s.get("p", ""))}</div>'
               f'<div style="display:flex;flex-direction:column;gap:16px">{lis}</div></div>')
        return top + mid + '<div></div>'
    if t == 'msg':
        mid = (f'<div class="z">{h(s["h"], s.get("sz", "s"))}'
               f'<div class="p" style="margin:22px 0 34px">{e(s.get("p", ""))}</div>'
               f'<div class="bubble">{e(s["msg"])}</div>'
               f'<div class="p" style="margin-top:26px;font-size:28px;color:#94a3b8">{e(s.get("obs", ""))}</div></div>')
        return top + mid + '<div></div>'
    if t == 'compara':
        rows = ''.join(f'<div class="t">{e(a)}</div><div class="a">{e(b)}</div><div class="b">{e(c)}</div>' for a, b, c in s['linhas'])
        mid = (f'<div class="z">{h(s["h"], s.get("sz", "s"))}<div class="cmp" style="margin-top:36px">'
               f'<div class="hd t"></div><div class="hd a">Planilha</div><div class="hd b" style="color:{LIME}">GymFlow</div>{rows}</div></div>')
        return top + mid + '<div></div>'
    if t == 'frase':
        mid = (f'<div class="z">{"<span class=kick>" + e(s["kick"]) + "</span>" if s.get("kick") else ""}'
               f'<div style="margin:30px 0 28px">{h(s["h"], s.get("sz", ""))}</div>'
               f'<div class="p">{e(s.get("p", ""))}</div></div>')
        return top + mid + (offer(s.get('nota', "Teste com o plano Gestão. Catraca não inclusa no teste.")) if s.get('oferta', True) else '<div></div>')
    if t == 'festa':
        mid = (f'<div class="z" style="text-align:center"><div style="width:220px;margin:0 auto 50px">{SYM}</div>'
               f'{h(s["h"], s.get("sz", ""))}<div class="p" style="margin-top:34px">{e(s.get("p", ""))}</div></div>')
        return f'<div class="z top" style="justify-content:center"><div class="logo">{LOGO}</div></div>' + mid + '<div></div>'
    if t == 'cta':
        mid = (f'<div class="z">{h(s["h"], s.get("sz", "s"))}<div class="p" style="margin-top:26px">{e(s.get("p", ""))}</div></div>')
        return top + mid + offer(s.get('nota', "Teste com o plano Gestão. Catraca não inclusa no teste."))
    raise ValueError(t)

# ---------------- STORY ----------------
def slide_story(s):
    t = s['t']
    top = f'<div class="z top"><div class="logo">{LOGO}</div><div class="tag">{e(s.get("tag", ""))}</div></div>'
    if t == 'dica':
        mid = (f'<div class="z"><span class="kick">{e(s.get("kick", "Dica de gestão"))}</span>'
               f'<div style="margin:40px 0 36px">{h(s["h"], s.get("sz", "m"))}</div><div class="p">{e(s["p"])}</div></div>')
        return top + mid + '<div class="z p" style="font-size:30px;color:#64748b">@appgymflow</div>'
    if t == 'pergunta':
        mid = (f'<div class="z"><span class="kick">{e(s.get("kick", "Pergunta do dia"))}</span>'
               f'<div style="margin:40px 0 36px">{h(s["h"], s.get("sz", "m"))}</div><div class="p">{e(s.get("p", ""))}</div></div>')
        bot = '<div class="z" style="border:3px dashed rgba(163,230,53,.5);border-radius:28px;padding:34px;font-size:34px;font-weight:700;color:#a3e635;text-align:center">Responda esta story ✉️</div>'
        return top + mid + bot
    if t == 'lista':
        lis = ''.join(f'<div class="li"><i></i>{e(x)}</div>' for x in s['itens'])
        mid = (f'<div class="z">{h(s["h"], s.get("sz", "s"))}<div style="display:flex;flex-direction:column;gap:18px;margin-top:44px">{lis}</div></div>')
        return top + mid + '<div class="z p" style="font-size:30px;color:#64748b">@appgymflow</div>'
    if t == 'oferta':
        mid = (f'<div class="z">{h(s["h"], s.get("sz", "m"))}<div class="p" style="margin-top:34px">{e(s.get("p", ""))}</div></div>')
        return top + mid + offer(s.get('nota', "Teste com o plano Gestão. Catraca não inclusa no teste."))
    if t == 'festa':
        mid = (f'<div class="z" style="text-align:center"><div style="width:260px;margin:0 auto 60px">{SYM}</div>'
               f'{h(s["h"], s.get("sz", "m"))}<div class="p" style="margin-top:40px">{e(s.get("p", ""))}</div></div>')
        return f'<div class="z top" style="justify-content:center"><div class="logo">{LOGO}</div></div>' + mid + '<div></div>'
    raise ValueError(t)

# ---------------- REELS ----------------
REELS_CSS = """.rl{width:1080px;height:1920px;position:relative;overflow:hidden;background:#020617;color:#fff}
.sc{position:absolute;inset:0;padding:300px 90px 420px;display:flex;flex-direction:column;justify-content:center;opacity:0;animation:cena var(--d) linear var(--s) both}
.sc .ln{opacity:0;animation:sobe .55s cubic-bezier(.2,.8,.2,1) both}
.sc .h{font-size:150px}.sc .h.m{font-size:118px}.sc .h.s{font-size:96px}
.sc .p{font-size:50px}
.sc .li{font-size:46px;padding:28px 32px}
.sc .kick{font-size:30px;padding:12px 26px}
.sc .offer{padding:42px 44px}.sc .offer .big{font-size:80px}.sc .offer .big2{font-size:54px}.sc .offer .small{font-size:30px}.sc .offer .url{font-size:34px}
.bar{position:absolute;left:90px;right:90px;top:200px;height:8px;border-radius:8px;background:#1e293b;overflow:hidden}
.bar i{display:block;height:100%;background:#a3e635;transform-origin:left;animation:barra var(--tot) linear 0s both}
.rlogo{position:absolute;left:90px;top:250px}.rlogo svg{height:72px;width:auto}
.gl{position:absolute;width:900px;height:900px;border-radius:50%;background:radial-gradient(closest-side,rgba(163,230,53,.18),rgba(163,230,53,0));animation:flut var(--tot) ease-in-out 0s both}
.pl{position:absolute;left:-60px;right:-60px;bottom:330px;opacity:.07}.pl svg{width:100%;height:auto}
.pl path{stroke-dasharray:80;stroke-dashoffset:80;animation:traco 2.2s ease-out 0s infinite}
@keyframes cena{0%{opacity:0;transform:scale(1.04)}4%{opacity:1;transform:scale(1)}95%{opacity:1}100%{opacity:0}}
@keyframes sobe{from{opacity:0;transform:translateY(60px)}to{opacity:1;transform:none}}
@keyframes barra{from{transform:scaleX(0)}to{transform:scaleX(1)}}
@keyframes flut{0%{transform:translate(300px,-300px)}50%{transform:translate(-200px,500px)}100%{transform:translate(250px,1100px)}}
@keyframes traco{to{stroke-dashoffset:0}}
"""

def cena_html(c):
    """Uma cena de Reels: lista de linhas que entram em sequência."""
    partes = []
    for k, (tipo, val) in enumerate(c['linhas']):
        delay = f'calc(var(--s) + {0.05 + k * 0.28:.2f}s)'
        if tipo == 'kick':
            el = f'<div><span class="kick">{e(val)}</span></div>'
        elif tipo in ('h', 'hm', 'hs'):
            el = h(val, {'h': '', 'hm': 'm', 'hs': 's'}[tipo])
        elif tipo == 'p':
            el = f'<div class="p">{e(val)}</div>'
        elif tipo == 'li':
            el = f'<div class="li"><i></i>{e(val)}</div>'
        elif tipo == 'num':
            el = f'<div class="num" style="font-size:300px">{e(val)}</div>'
        elif tipo == 'offer':
            el = offer(val or "Teste com o plano Gestão. Catraca não inclusa no teste.", "Link na bio")
        else:
            raise ValueError(tipo)
        partes.append(f'<div class="ln" style="animation-delay:{delay};margin-bottom:30px">{el}</div>')
    return ''.join(partes)

def reels_html(r):
    t = 0.0
    cenas = []
    for c in r['cenas']:
        d = c.get('dur', 3.0)
        cenas.append(f'<div class="sc" style="--s:{t:.2f}s;--d:{d:.2f}s">{cena_html(c)}</div>')
        t += d
    tot = t
    corpo = (f'<div class="rl" style="--tot:{tot:.2f}s"><div class="gl"></div><div class="pl">{SYM}</div>'
             f'<div class="bar"><i></i></div><div class="rlogo">{LOGO}</div>{"".join(cenas)}</div>')
    return corpo, tot

def doc(css, body):
    return f"<html><head><meta charset=utf-8><style>{BASE}{css}</style></head><body>{body}</body></html>"

async def render_reels(pg, r, saida, fps=30):
    corpo, tot = reels_html(r)
    await pg.set_viewport_size({'width': 1080, 'height': 1920})
    await pg.set_content(doc(REELS_CSS, corpo))
    await pg.wait_for_timeout(200)
    await pg.evaluate("document.getAnimations().forEach(a=>a.pause())")
    tmp = tempfile.mkdtemp()
    n = int(tot * fps)
    for f in range(n):
        ms = f * 1000 / fps
        await pg.evaluate(f"document.getAnimations().forEach(a=>{{a.currentTime={ms}}})")
        await pg.screenshot(path=f'{tmp}/{f:05d}.jpg', type='jpeg', quality=92)
    # capa: quadro com a primeira cena completa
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
    saida = sys.argv[1]
    so = set(sys.argv[2:])
    os.makedirs(saida, exist_ok=True)
    async with async_playwright() as pw:
        b = await pw.chromium.launch()
        pg = await b.new_page(viewport={'width': 1080, 'height': 1350})
        for p in FEED_POSTS:
            if so and p['id'] not in so:
                continue
            n = len(p['slides'])
            for i, s in enumerate(p['slides'], 1):
                body = f'<div class="fr feed">{bg(330)}{slide_feed(s, i, n)}</div>'
                await pg.set_viewport_size({'width': 1080, 'height': 1350})
                await pg.set_content(doc(FEED, body)); await pg.wait_for_timeout(80)
                nome = p['id'] + (f'_{i}' if n > 1 else '') + '.jpg'
                await pg.screenshot(path=os.path.join(saida, nome), type='jpeg', quality=92)
        for s in STORIES:
            if so and s['id'] not in so:
                continue
            body = f'<div class="fr story">{bg(520)}{slide_story(s)}</div>'
            await pg.set_viewport_size({'width': 1080, 'height': 1920})
            await pg.set_content(doc(STORY, body)); await pg.wait_for_timeout(80)
            await pg.screenshot(path=os.path.join(saida, s['id'] + '.jpg'), type='jpeg', quality=92)
        for r in REELS:
            if so and r['id'] not in so:
                continue
            tot = await render_reels(pg, r, saida)
            print(f"reels {r['id']}: {tot:.1f}s")
        await b.close()

if __name__ == '__main__':
    asyncio.run(main())
