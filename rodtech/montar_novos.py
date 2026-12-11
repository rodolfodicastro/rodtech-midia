"""Acrescenta ao posts.json da raiz (@rodtech.ti) os posts e stories de rodtech/conteudo.py que ainda não estão lá.
Uso: python3 rodtech/montar_novos.py
"""
import json, os, sys
AQUI = os.path.dirname(os.path.abspath(__file__)); RAIZ = os.path.dirname(AQUI); sys.path.insert(0, AQUI)
from conteudo import FEED_POSTS, STORIES

def caminho(n):
    assert os.path.exists(os.path.join(RAIZ, 'midia', n)), n
    return f'midia/{n}'

destino = os.path.join(RAIZ, 'posts.json')
dados = json.load(open(destino, encoding='utf-8'))
ids = {p['id'] for p in dados['posts']}
novos = [{'id': s['id'], 'tipo': 'story', 'data_hora': s['data'] + ':00-03:00', 'imagens': [caminho(s['id'] + '.jpg')], 'status': 'pendente'} for s in STORIES]
for p in FEED_POSTS:
    n = len(p['slides'])
    novos.append({'id': p['id'], 'data_hora': p['data'] + ':00-03:00',
                  'imagens': [caminho(p['id'] + (f'_{i}' if n > 1 else '') + '.jpg') for i in range(1, n + 1)],
                  'legenda': p['legenda'], 'status': 'pendente'})
add = [p for p in novos if p['id'] not in ids]
dados['posts'] = sorted(dados['posts'] + add, key=lambda x: x['data_hora'])
json.dump(dados, open(destino, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
print('acrescentados:', len(add))
