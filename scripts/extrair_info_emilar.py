#!/usr/bin/env python3
import re

with open('dados/debug/emilar_produto_detalhe.html', 'r', encoding='utf-8') as f:
    html = f.read()

# Procura por dados estruturados (JSON-LD Schema.org)
matches = re.findall(r'<script type="application/ld\+json"[^>]*>(.*?)</script>', html, re.DOTALL)
for m in matches:
    if 'Product' in m or 'SKU' in m:
        print('=== JSON-LD (Schema.org) ===')
        print(m[:2000])
        print()

# Procura por dados na página
if 'Informações do Produto' in html:
    idx = html.find('Informações do Produto')
    print('=== SEÇÃO: Informações do Produto ===')
    print(html[idx:idx+1500])
