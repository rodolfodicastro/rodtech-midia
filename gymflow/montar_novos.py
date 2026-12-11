"""Acrescenta ao gymflow/posts.json os posts de NOVOS_FEED, NOVOS_STORIES e NOVOS_REELS (conteudo.py) que ainda não estão lá.
Uso: python3 gymflow/montar_novos.py
"""
import json, os, subprocess, sys
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI)
from conteudo import NOVOS_FEED, NOVOS_STORIES, NOVOS_REELS, RODAPE, TAGS, MUSICA

def caminho(n):
    assert os.path.exists(os.path.join(AQUI, 'midia', n)), n
    return f'gymflow/midia/{n}'

destino = os.path.join(AQUI, 'posts.json')
dados = json.load(open(destino, encoding='utf-8'))
ids = {p['id'] for p in dados['posts']}
novos = []
for s in NOVOS_STORIES:
    novos.append({'id': s['id'], 'tipo': 'story', 'data_hora': s['data'] + ':00-03:00', 'imagens': [caminho(s['id'] + '.jpg')], 'status': 'pendente'})
for p in NOVOS_FEED:
    n = len(p['slides'])
    imgs = [caminho(p['id'] + (f'_{i}' if n > 1 else '') + '.jpg') for i in range(1, n + 1)]
    leg = p['legenda'] + ('' if p.get('sem_rodape') else RODAPE) + TAGS
    novos.append({'id': p['id'], 'tipo': 'feed', 'data_hora': p['data'] + ':00-03:00', 'imagens': imgs, 'legenda': leg, 'status': 'pendente'})
def duracao(n):
    out = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0',
                          os.path.join(AQUI, 'midia', n)], capture_output=True, text=True, check=True).stdout
    return round(float(out.strip()), 1)

for r in NOVOS_REELS:
    leg = r['legenda'] + ('' if r.get('sem_rodape') else RODAPE) + TAGS
    novos.append({'id': r['id'], 'tipo': 'reels', 'data_hora': r['data'] + ':00-03:00', 'video': caminho(r['id'] + '.mp4'),
                  'capa': caminho(r['id'] + '_capa.jpg'), 'duracao_s': duracao(r['id'] + '.mp4'), 'musica': MUSICA,
                  'legenda': leg, 'status': 'pendente'})
add = [p for p in novos if p['id'] not in ids]
dados['posts'] = sorted(dados['posts'] + add, key=lambda x: x['data_hora'])
json.dump(dados, open(destino, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
print('acrescentados:', len(add))
