"""Acrescenta ao gymflow/posts.json os posts de NOVOS_FEED e NOVOS_STORIES (conteudo.py) que ainda não estão lá.
Uso: python3 gymflow/montar_novos.py
"""
import json, os, sys
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI)
from conteudo import NOVOS_FEED, NOVOS_STORIES, RODAPE, TAGS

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
add = [p for p in novos if p['id'] not in ids]
dados['posts'] = sorted(dados['posts'] + add, key=lambda x: x['data_hora'])
json.dump(dados, open(destino, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
print('acrescentados:', len(add))
