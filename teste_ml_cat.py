import json
from pathlib import Path

caminho = Path('dados/categorias/ml_categorias_completo.json')
print(f'Analisando: {caminho}')
print(f'Existe: {caminho.exists()}')
print(f'Tamanho: {caminho.stat().st_size / 1024 / 1024:.2f} MB')

with open(caminho, 'r', encoding='utf-8') as f:
    dados = json.load(f)

print(f'\nTipo raiz: {type(dados).__name__}')

if isinstance(dados, list):
    print(f'Total itens: {len(dados)}')
    if len(dados) > 0:
        print(f'Tipo primeiro: {type(dados[0]).__name__}')
        if isinstance(dados[0], dict):
            print(f'Chaves: {list(dados[0].keys())}')
            print(f'Exemplo: {str(dados[0])[:150]}...')
        else:
            print(f'Primeiro valor: {dados[0]}')
            
elif isinstance(dados, dict):
    print(f'Chaves raiz: {list(dados.keys())}')
    for k, v in list(dados.items())[:3]:
        tipo = type(v).__name__
        tamanho = len(v) if hasattr(v, '__len__') else 'N/A'
        print(f'  {k}: tipo={tipo}, len={tamanho}')
