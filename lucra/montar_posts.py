"""Monta lucra/posts.json a partir de lucra/conteudo.py e das mídias em lucra/midia.
Uso: python3 lucra/montar_posts.py
"""
import json, os, subprocess, sys
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI)
from conteudo import FEED_POSTS, STORIES, REELS, RODAPE, TAGS, MUSICA

def iso(d): return d + ':00-03:00'
def dur(p):
    out = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', p],
                         capture_output=True, text=True, check=True).stdout
    return round(float(out), 1)
def leg(p): return p['legenda'] + ('' if p.get('sem_rodape') else RODAPE) + TAGS
def caminho(n):
    c = f'lucra/midia/{n}'
    assert os.path.exists(os.path.join(AQUI, 'midia', n)), c
    return c

posts = []
for s in STORIES:
    posts.append({'id': s['id'], 'tipo': 'story', 'data_hora': iso(s['data']), 'imagens': [caminho(s['id'] + '.jpg')], 'status': 'pendente'})
for p in FEED_POSTS:
    n = len(p['slides'])
    imgs = [caminho(p['id'] + (f'_{i}' if n > 1 else '') + '.jpg') for i in range(1, n + 1)]
    posts.append({'id': p['id'], 'tipo': 'feed', 'data_hora': iso(p['data']), 'imagens': imgs, 'legenda': leg(p), 'status': 'pendente'})
for r in REELS:
    v = caminho(r['id'] + '.mp4')
    posts.append({'id': r['id'], 'tipo': 'reels', 'data_hora': iso(r['data']), 'video': v, 'capa': caminho(r['id'] + '_capa.jpg'),
                  'duracao_s': dur(os.path.join(AQUI, 'midia', r['id'] + '.mp4')), 'musica': MUSICA, 'legenda': leg(r), 'status': 'pendente'})
posts.sort(key=lambda x: x['data_hora'])
destino = os.path.join(AQUI, 'posts.json')
antigo = {}
if os.path.exists(destino):
    antigo = {p['id']: p for p in json.load(open(destino, encoding='utf-8'))['posts']}
for p in posts:  # preserva o status do que já foi publicado
    if p['id'] in antigo and antigo[p['id']].get('status') != 'pendente':
        p.update({k: v for k, v in antigo[p['id']].items() if k not in ('legenda',)})
json.dump({'conta': '@lucrastudio', 'robo_ativo': True, 'posts': posts}, open(destino, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
from collections import Counter
print(len(posts), dict(Counter(p['tipo'] for p in posts)), posts[0]['data_hora'], '->', posts[-1]['data_hora'])
