import json

with open('dados/categorias/shopee_categorias_COMPLETO.json', 'r', encoding='utf-8') as f:
    cats = json.load(f)

print(f'Total categorias: {len(cats)}')

# Analisa problemas
problemas = []
for i, cat in enumerate(cats):
    if not isinstance(cat, dict):
        problemas.append((i, 'nao_dict', type(cat).__name__))
    elif 'categoria_final_nome' not in cat:
        problemas.append((i, 'sem_campo_nome', list(cat.keys())))
    elif not cat.get('categoria_final_nome') or not str(cat.get('categoria_final_nome')).strip():
        problemas.append((i, 'nome_vazio', cat.get('categoria_final_id', 'sem_id')))

print(f'\nProblemas encontrados: {len(problemas)}')
for i, tipo, info in problemas[:10]:
    print(f'  [{i}] {tipo}: {str(info)[:80]}')

# Verifica 39%
idx_39 = int(len(cats) * 0.39)
print(f'\nIndice 39% = {idx_39}')
if idx_39 < len(cats):
    c = cats[idx_39]
    print(f'Categoria em 39%:')
    print(f'  Tipo: {type(c).__name__}')
    if isinstance(c, dict):
        print(f'  Chaves: {list(c.keys())}')
        print(f'  Nome: {c.get("categoria_final_nome", "N/A")}')
        print(f'  ID: {c.get("categoria_final_id", "N/A")}')
