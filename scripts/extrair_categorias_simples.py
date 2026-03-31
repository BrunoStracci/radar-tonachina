#!/usr/bin/env python3
"""Extrair categorias do site Emilar"""
import requests, re

url = 'https://www.emilar.com.br'
headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}

try:
    r = requests.get(url, headers=headers, timeout=30)
    html = r.text

    # Procura por todos os links de categoria
    matches = re.findall(r'category&amp;path=([\d\-]+)[^\"\'>]*[>\'\"][^<]*>([^<]+)', html)

    categorias = {}
    for path, text in matches:
        text = text.strip()
        if text and len(text) > 1:
            categorias[path] = text

    # Também tenta outro padrão
    matches2 = re.findall(r'category&path=([\d\-]+)[^\"\'>]*[>\'\"][^<]*>([^<]+)', html)
    for path, text in matches2:
        text = text.strip()
        if text and len(text) > 1 and path not in categorias:
            categorias[path] = text

    print('=' * 70)
    print('CATEGORIAS ENCONTRADAS NO SITE EMILAR')
    print('=' * 70)

    # Separa em principais e subcategorias
    principais = []
    subcategorias = []

    for path, nome in sorted(categorias.items(), key=lambda x: x[0]):
        if '-' in path:
            subcategorias.append((path, nome))
        else:
            principais.append((path, nome))

    print('\n📂 CATEGORIAS PRINCIPAIS:\n')
    for path, nome in principais:
        print(f'  ("{path}", "{nome}"),')

    print('\n📁 SUBCATEGORIAS:\n')
    for path, nome in subcategorias:
        print(f'  ("{path}", "{nome}"),')

    print(f'\n\nTotal: {len(principais)} principais + {len(subcategorias)} sub = {len(categorias)} total')

except Exception as e:
    print(f'Erro: {e}')
