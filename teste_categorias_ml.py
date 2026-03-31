import json
from pathlib import Path

caminho = Path('dados/categorias/mercado_livre_categorias_completo.json')
with open(caminho, 'r', encoding='utf-8') as f:
    dados = json.load(f)

print(f'Tipo: {type(dados).__name__}')
print(f'Len: {len(dados)}')

if isinstance(dados, list) and len(dados) > 0:
    print(f'Primeiro item tipo: {type(dados[0]).__name__}')
    if isinstance(dados[0], dict):
        print(f'Chaves: {list(dados[0].keys())}')
        tem_sub = 'subcategorias' in dados[0]
        print(f'Tem subcategorias: {tem_sub}')
        if tem_sub:
            print(f'Tipo subcategorias: {type(dados[0]["subcategorias"]).__name__}')
            print(f'Len subcategorias: {len(dados[0]["subcategorias"])}')
            if dados[0]["subcategorias"]:
                print(f'Primeira sub tipo: {type(dados[0]["subcategorias"][0]).__name__}')
                print(f'Primeira sub: {dados[0]["subcategorias"][0]}')

# Testar a lógica de expansão
categorias_expandidas = []
for cat in dados:
    if not isinstance(cat, dict):
        continue
    # Adiciona categoria principal
    cat_principal = {
        'id': cat.get('id', ''),
        'nome': cat.get('nome', ''),
        'url': cat.get('url', '')
    }
    categorias_expandidas.append(cat_principal)
    
    # Adiciona subcategorias
    if 'subcategorias' in cat and isinstance(cat['subcategorias'], list):
        for sub in cat['subcategorias']:
            if isinstance(sub, dict):
                categorias_expandidas.append({
                    'id': sub.get('id', ''),
                    'nome': sub.get('nome', ''),
                    'url': sub.get('url', ''),
                    'categoria_pai': cat.get('nome', '')
                })

print(f'\nTotal expandido: {len(categorias_expandidas)}')
if categorias_expandidas:
    print(f'Primeiro expandido: {categorias_expandidas[0]}')
