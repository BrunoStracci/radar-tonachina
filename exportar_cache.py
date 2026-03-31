import sqlite3
import csv
from pathlib import Path

db_path = Path(r'C:\Users\bruno\CascadeProjects\radar_tonachina\dados\cache\cache_pdf.db')
if not db_path.exists():
    print('Cache nao encontrado')
    exit()

conn = sqlite3.connect(str(db_path))
conn.row_factory = sqlite3.Row

# Listar tabelas
tables = conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
print(f'Tabelas: {[t[0] for t in tables]}')

# Verificar schema da tabela produtos
try:
    cols = conn.execute('PRAGMA table_info(produtos)').fetchall()
    print(f'\nColunas: {[c[1] for c in cols]}')
    
    # Contar produtos BMAX
    count = conn.execute("SELECT COUNT(*) FROM produtos WHERE fornecedor='BMAX'").fetchone()[0]
    print(f'\nProdutos BMAX no cache: {count}')
    
    # Exportar para CSV
    if count > 0:
        csv_path = Path(r'C:\Users\bruno\CascadeProjects\radar_tonachina\relatorios\BMAX_2026-03-31.csv')
        csv_path.parent.mkdir(parents=True, exist_ok=True)
        
        rows = conn.execute("SELECT * FROM produtos WHERE fornecedor='BMAX'").fetchall()
        with open(csv_path, 'w', newline='', encoding='utf-8-sig') as f:
            writer = csv.writer(f)
            writer.writerow([c[1] for c in cols])
            writer.writerows(rows)
        
        print(f'\nCSV exportado: {csv_path} ({count} produtos)')
        
        # Amostra
        print('\nPrimeiros 5 produtos:')
        for row in rows[:5]:
            cod = row['codigo_produto'] or '---'
            titulo = row['titulo'][:40] if row['titulo'] else '---'
            print(f"  - {cod}: {titulo}... R${row['valor_unitario']}")
except Exception as e:
    print(f'Erro: {e}')

conn.close()
