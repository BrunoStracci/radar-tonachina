#!/usr/bin/env python3
"""
Extrator COMPLETO de Categorias Shopee via API
Extrai todas as 1459 categorias usando a API oficial
"""

import requests
import json
import csv
from pathlib import Path
from typing import List, Dict

OUTPUT_DIR = Path("dados")
OUTPUT_DIR.mkdir(exist_ok=True)


class ExtratorShopeeAPI:
    def __init__(self):
        self.todas_categorias = []
        self.api_url = "https://seller.shopee.com.br/help/api/v3/global_category/list/"
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Accept': 'application/json',
            'Referer': 'https://seller.shopee.com.br/edu/category-guide/'
        }
        
    def extrair_todas(self):
        """Extrai todas as páginas da API"""
        print("=" * 70)
        print("EXTRATOR COMPLETO - API SHOPEE")
        print("=" * 70)
        
        page = 1
        size = 100  # Aumenta para pegar mais por página
        total = None
        
        while True:
            print(f"\n[PÁGINA {page}]")
            
            params = {
                'page': page,
                'size': size
            }
            
            try:
                response = requests.get(self.api_url, params=params, headers=self.headers, timeout=30)
                
                if response.status_code != 200:
                    print(f"[ERRO] Status {response.status_code}")
                    break
                
                data = response.json()
                
                if data.get('code') != 0:
                    print(f"[ERRO] API retornou código {data.get('code')}")
                    break
                
                # Primeira página - pega total
                if total is None:
                    total = data['data']['total']
                    print(f"[INFO] Total de categorias: {total}")
                
                categorias = data['data']['global_cats']
                print(f"[OK] {len(categorias)} categorias extraídas")
                
                if not categorias:
                    break
                
                # Processa cada categoria
                for cat in categorias:
                    self._processar_categoria(cat)
                
                # Verifica se tem mais páginas
                if len(self.todas_categorias) >= total:
                    print(f"\n[OK] Todas as {total} categorias extraídas!")
                    break
                
                page += 1
                
            except Exception as e:
                print(f"[ERRO] {e}")
                break
        
        print(f"\n[TOTAL] {len(self.todas_categorias)} categorias únicas extraídas")
    
    def _processar_categoria(self, cat: Dict):
        """Processa uma categoria e extrai hierarquia"""
        path = cat.get('path', [])
        
        # Monta estrutura nivelada
        categoria_data = {
            'categoria': '',
            'categoria_id': '',
            'subcategoria': '',
            'subcategoria_id': '',
            'nivel3': '',
            'nivel3_id': '',
            'nivel4': '',
            'nivel4_id': '',
            'nivel5': '',
            'nivel5_id': '',
            'categoria_final_id': cat.get('category_id', ''),
            'categoria_final_nome': cat.get('category_name', '')
        }
        
        # Preenche hierarquia baseado no path
        for i, nivel in enumerate(path):
            if i == 0:
                categoria_data['categoria'] = nivel.get('category_name', '')
                categoria_data['categoria_id'] = str(nivel.get('category_id', ''))
            elif i == 1:
                categoria_data['subcategoria'] = nivel.get('category_name', '')
                categoria_data['subcategoria_id'] = str(nivel.get('category_id', ''))
            elif i == 2:
                categoria_data['nivel3'] = nivel.get('category_name', '')
                categoria_data['nivel3_id'] = str(nivel.get('category_id', ''))
            elif i == 3:
                categoria_data['nivel4'] = nivel.get('category_name', '')
                categoria_data['nivel4_id'] = str(nivel.get('category_id', ''))
            elif i == 4:
                categoria_data['nivel5'] = nivel.get('category_name', '')
                categoria_data['nivel5_id'] = str(nivel.get('category_id', ''))
        
        self.todas_categorias.append(categoria_data)
    
    def salvar_csv(self, filename: str = "shopee_categorias_COMPLETO.csv"):
        """Salva CSV completo"""
        if not self.todas_categorias:
            print("[AVISO] Nenhuma categoria para salvar")
            return
        
        output_path = OUTPUT_DIR / filename
        
        with open(output_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow([
                'CATEGORIA', 'SUBCATEGORIA', '3O_NIVEL', '4O_NIVEL', '5O_NIVEL', 
                'ID_CATEGORIA'
            ])
            
            for cat in self.todas_categorias:
                # Usa o ID final (mais específico)
                writer.writerow([
                    cat['categoria'],
                    cat['subcategoria'],
                    cat['nivel3'],
                    cat['nivel4'],
                    cat['nivel5'],
                    cat['categoria_final_id']
                ])
        
        print(f"\n[OK] CSV salvo: {output_path}")
        print(f"   Total: {len(self.todas_categorias)} categorias")
    
    def salvar_json(self, filename: str = "shopee_categorias_COMPLETO.json"):
        """Salva JSON completo"""
        output_path = OUTPUT_DIR / filename
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(self.todas_categorias, f, ensure_ascii=False, indent=2)
        
        print(f"[OK] JSON salvo: {output_path}")
    
    def gerar_estatisticas(self):
        """Gera estatísticas"""
        if not self.todas_categorias:
            return
        
        from collections import Counter
        
        cats_principais = Counter(c['categoria'] for c in self.todas_categorias)
        
        com_nivel3 = sum(1 for c in self.todas_categorias if c['nivel3'])
        com_nivel4 = sum(1 for c in self.todas_categorias if c['nivel4'])
        com_nivel5 = sum(1 for c in self.todas_categorias if c['nivel5'])
        
        print("\n" + "=" * 70)
        print("ESTATÍSTICAS")
        print("=" * 70)
        print(f"Total de categorias: {len(self.todas_categorias)}")
        print(f"Categorias principais: {len(cats_principais)}")
        print(f"\nProfundidade:")
        print(f"  Com 3º nível: {com_nivel3} ({100*com_nivel3//len(self.todas_categorias)}%)")
        print(f"  Com 4º nível: {com_nivel4} ({100*com_nivel4//len(self.todas_categorias)}%)")
        print(f"  Com 5º nível: {com_nivel5} ({100*com_nivel5//len(self.todas_categorias)}%)")
        
        print(f"\nTop 10 Categorias Principais:")
        for cat, count in cats_principais.most_common(10):
            print(f"  - {cat}: {count}")
        
        print("=" * 70)


def main():
    extrator = ExtratorShopeeAPI()
    
    # Extrai todas as categorias
    extrator.extrair_todas()
    
    # Salva resultados
    extrator.salvar_csv()
    extrator.salvar_json()
    
    # Mostra estatísticas
    extrator.gerar_estatisticas()
    
    print("\n[OK] Extração completa finalizada!")


if __name__ == "__main__":
    main()
