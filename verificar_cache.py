import sqlite3
import sys

try:
    conn = sqlite3.connect('cache_clink.db')
    cursor = conn.cursor()
    
    # Lista tabelas
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = cursor.fetchall()
    print(f"Tabelas encontradas: {[t[0] for t in tables]}")
    
    # Conta produtos
    if ('produtos',) in tables:
        cursor.execute('SELECT COUNT(*) FROM produtos')
        count = cursor.fetchone()[0]
        print(f"Total de produtos no cache: {count}")
        
        if count > 0:
            cursor.execute('SELECT codigo_produto, titulo, valor_unitario FROM produtos LIMIT 3')
            produtos = cursor.fetchall()
            print("\nPrimeiros 3 produtos:")
            for p in produtos:
                print(f"  - {p[0]}: {p[1][:50]}... (R$ {p[2]})")
    else:
        print("Tabela 'produtos' não encontrada!")
    
    conn.close()
except Exception as e:
    print(f"Erro: {e}")
    sys.exit(1)
