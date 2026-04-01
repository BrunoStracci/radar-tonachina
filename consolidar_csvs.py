import pandas as pd
import os

pasta = 'dados/fornecedores_novos'
files = [f for f in os.listdir(pasta) if f.endswith('.csv') and f != 'catalogos_consolidados.csv']

if not files:
    print("[ERRO] Nenhum CSV encontrado")
    exit(1)

dfs = []
for f in files:
    try:
        df = pd.read_csv(os.path.join(pasta, f))
        dfs.append(df)
        print(f"[OK] {f}: {len(df)} produtos")
    except Exception as e:
        print(f"[ERRO] {f}: {e}")

if dfs:
    consolidated = pd.concat(dfs, ignore_index=True)
    consolidated['id'] = consolidated.apply(lambda row: f"{row['fornecedor'][:3].upper()}{str(row.name).zfill(5)}", axis=1)
    consolidated.to_csv(os.path.join(pasta, 'catalogos_consolidados.csv'), index=False, encoding='utf-8-sig')
    print(f"\n[SUCESSO] Consolidado: {len(consolidated)} produtos de {len(files)} fornecedores")
    print(f"[ARQUIVO] dados/fornecedores_novos/catalogos_consolidados.csv")
else:
    print("[ERRO] Nenhum dado para consolidar")
