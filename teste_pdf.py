import sys
sys.path.insert(0, r'C:\Users\bruno\CascadeProjects\radar_tonachina')
from modulo02_motor_de_busca.coletor_pdf_v1 import CatalogoPDFColetor
from pathlib import Path
from modulo01_configuracoes import log
import fitz

log.info('=== TESTE: Pagina 3 (Novidades) ===')
coletor = CatalogoPDFColetor(fornecedor='BMAX', perfil='bmax', pular_paginas_em_cache=False)
doc = fitz.open(r'C:\Users\bruno\Downloads\BMAX-Catálogo25032026 (1).pdf')
prods = coletor._processar_pagina(doc, 2, Path(r'C:\Users\bruno\Downloads\BMAX-Catálogo25032026 (1).pdf'))
log.info(f'Produtos extraidos: {len(prods)}')
for p in prods:
    cod = p.codigo_produto or '---'
    log.info(f'  > {cod}: {p.titulo[:50]} | R${p.valor_unitario} | conf={p.confianca:.2f}')
doc.close()
print(f'\nTotal: {len(prods)} produtos')
