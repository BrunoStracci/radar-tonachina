import json
from pathlib import Path

caminho = Path('dados/categorias/ml_categorias_completo.json')
with open(caminho, 'r', encoding='utf-8') as f:
    dados = json.load(f)

print(f'Tipo raiz: {type(dados).__name__}')
print(f'Total chaves: {len(dados)}')

# Pega primeira chave
primeira_chave = list(dados.keys())[0]
primeiro_valor = dados[primeira_chave]

print(f'\nExemplo chave: {primeira_chave}')
print(f'Tipo valor: {type(primeiro_valor).__name__}')
if isinstance(primeiro_valor, dict):
    print(f'Chaves: {list(primeiro_valor.keys())}')
    for k, v in primeiro_valor.items():
        tipo = type(v).__name__
        preview = str(v)[:80] if not isinstance(v, (dict, list)) else f'[{tipo} len={len(v)}]'
        print(f'  {k}: {preview}')
