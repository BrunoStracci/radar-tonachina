#!/usr/bin/env python3
"""
Extrator de Categorias Shopee via API
Tenta extrair via API pública da Shopee Brasil
"""

import requests
import json
import csv
from pathlib import Path
from typing import List, Dict
from dataclasses import dataclass

OUTPUT_DIR = Path("dados")
OUTPUT_DIR.mkdir(exist_ok=True)


@dataclass
class CategoriaShopee:
    categoria_id: str = ""
    categoria: str = ""
    subcategoria_id: str = ""
    subcategoria: str = ""
    nivel3_id: str = ""
    nivel3_nome: str = ""
    nivel4_id: str = ""
    nivel4_nome: str = ""
    nivel5_id: str = ""
    nivel5_nome: str = ""


class ExtratorShopeeAPI:
    def __init__(self):
        self.categorias: List[CategoriaShopee] = []
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Accept': 'application/json',
            'Referer': 'https://shopee.com.br/'
        })
    
    def extrair_via_api(self):
        """Tenta extrair via API pública"""
        print("=" * 70)
        print("EXTRATOR DE CATEGORIAS SHOPEE - VIA API")
        print("=" * 70)
        
        # API da Shopee para categorias
        api_url = "https://shopee.com.br/api/v4/pages/get_category_tree"
        
        try:
            print(f"\n[INFO] Acessando API: {api_url}")
            response = self.session.get(api_url, timeout=30)
            
            print(f"[INFO] Status: {response.status_code}")
            
            if response.status_code != 200:
                print(f"[ERRO] API retornou status {response.status_code}")
                return False
            
            data = response.json()
            
            if 'data' not in data or 'category_list' not in data['data']:
                print(f"[ERRO] Estrutura inesperada. Chaves: {list(data.keys())}")
                return False
            
            categorias = data['data']['category_list']
            print(f"[OK] {len(categorias)} categorias principais encontradas\n")
            
            # Processa recursivamente
            for cat in categorias:
                self._processar_categoria(cat, [], 0)
            
            return True
            
        except Exception as e:
            print(f"[ERRO] {e}")
            return False
    
    def _processar_categoria(self, cat: Dict, hierarquia: List[Dict], nivel: int):
        """Processa categoria recursivamente"""
        cat_id = str(cat.get('catid', ''))
        nome = cat.get('name', '')
        
        if not nome:
            return
        
        # Adiciona ao caminho
        caminho = hierarquia + [{'id': cat_id, 'nome': nome, 'nivel': nivel}]
        
        # Se tem filhos, processa recursivamente
        children = cat.get('children', [])
        if children:
            for child in children:
                self._processar_categoria(child, caminho, nivel + 1)
        else:
            # Folha - cria registro nivelado
            self._criar_registro(caminho)
        
        # Mostra progresso
        if nivel <= 2:
            prefix = "  " * nivel
            print(f"{prefix}[N{nivel}] {nome} (ID: {cat_id}) - {len(children)} filhos")
    
    def _criar_registro(self, caminho: List[Dict]):
        """Cria registro nivelado a partir do caminho"""
        cat = CategoriaShopee()
        
        for item in caminho:
            n = item['nivel']
            if n == 0:
                cat.categoria_id = item['id']
                cat.categoria = item['nome']
            elif n == 1:
                cat.subcategoria_id = item['id']
                cat.subcategoria = item['nome']
            elif n == 2:
                cat.nivel3_id = item['id']
                cat.nivel3_nome = item['nome']
            elif n == 3:
                cat.nivel4_id = item['id']
                cat.nivel4_nome = item['nome']
            elif n == 4:
                cat.nivel5_id = item['id']
                cat.nivel5_nome = item['nome']
        
        self.categorias.append(cat)
    
    def salvar_csv(self, filename: str = "shopee_categorias_API.csv"):
        """Salva CSV nivelado"""
        if not self.categorias:
            print("[AVISO] Nenhuma categoria para salvar")
            return
        
        output_path = OUTPUT_DIR / filename
        
        with open(output_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow([
                'CATEGORIA_ID', 'CATEGORIA',
                'SUBCATEGORIA_ID', 'SUBCATEGORIA',
                'NIVEL3_ID', 'NIVEL3_NOME',
                'NIVEL4_ID', 'NIVEL4_NOME',
                'NIVEL5_ID', 'NIVEL5_NOME'
            ])
            
            for cat in self.categorias:
                writer.writerow([
                    cat.categoria_id, cat.categoria,
                    cat.subcategoria_id, cat.subcategoria,
                    cat.nivel3_id, cat.nivel3_nome,
                    cat.nivel4_id, cat.nivel4_nome,
                    cat.nivel5_id, cat.nivel5_nome
                ])
        
        print(f"\n[INFO] CSV salvo: {output_path}")
        print(f"       Total: {len(self.categorias)} registros nivelados")
    
    def gerar_resumo(self):
        """Gera resumo"""
        if not self.categorias:
            return
        
        cats_raiz = set(c.categoria for c in self.categorias)
        subcats = set(c.subcategoria for c in self.categorias)
        n3 = set(c.nivel3_nome for c in self.categorias if c.nivel3_nome)
        n4 = set(c.nivel4_nome for c in self.categorias if c.nivel4_nome)
        n5 = set(c.nivel5_nome for c in self.categorias if c.nivel5_nome)
        
        print("\n" + "=" * 70)
        print("RESUMO")
        print("=" * 70)
        print(f"  Categorias raiz:    {len(cats_raiz)}")
        print(f"  Subcategorias:      {len(subcats)}")
        print(f"  3o nivel:           {len(n3)}")
        print(f"  4o nivel:           {len(n4)}")
        print(f"  5o nivel:           {len(n5)}")
        print(f"  Total caminhos:     {len(self.categorias)}")
        print("=" * 70)


def main():
    extrator = ExtratorShopeeAPI()
    
    sucesso = extrator.extrair_via_api()
    
    if sucesso and extrator.categorias:
        extrator.salvar_csv()
        extrator.gerar_resumo()
        print("\n[OK] Extracao concluida com sucesso!")
    else:
        print("\n[ERRO] Falha na extracao via API")
        print("[INFO] A API pode estar bloqueando requests diretos")


if __name__ == "__main__":
    main()
