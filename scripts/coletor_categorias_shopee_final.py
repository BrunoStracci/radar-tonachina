#!/usr/bin/env python3
"""
Coletor COMPLETO de Categorias Shopee via API
Extrai hierarquia completa: Categoria > Subcategoria > 3º > 4º > 5º nível + IDs
"""

import requests
import json
import csv
from pathlib import Path
from typing import List, Dict, Any
from dataclasses import dataclass, asdict

OUTPUT_DIR = Path("dados")
OUTPUT_DIR.mkdir(exist_ok=True)


@dataclass
class CategoriaShopeeCompleta:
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
    
    def to_dict(self):
        return asdict(self)


class ColetorCategoriasShopee:
    def __init__(self):
        self.categorias: List[CategoriaShopeeCompleta] = []
        self.arvore: List[Dict] = []
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Accept': 'application/json',
            'Accept-Language': 'pt-BR,pt;q=0.9',
            'Referer': 'https://shopee.com.br/'
        })
        
    def extrair_todas_categorias(self):
        """Extrai hierarquia completa de categorias da Shopee via API"""
        print("=" * 70)
        print("COLETOR DE CATEGORIAS SHOPEE - API COMPLETA")
        print("=" * 70)
        print()
        
        # Tenta multiplas APIs
        apis = [
            "https://shopee.com.br/api/v4/pages/get_category_tree",
            "https://shopee.com.br/api/v4/official_shop/get_categories",
            "https://shopee.com.br/api/v4/category/get_categories",
        ]
        
        data = None
        for api_url in apis:
            try:
                print(f"[INFO] Tentando: {api_url}")
                response = self.session.get(api_url, timeout=30)
                
                if response.status_code == 200:
                    data = response.json()
                    print(f"[OK] API respondida com sucesso")
                    break
                else:
                    print(f"[AVISO] Status {response.status_code}")
                    
            except Exception as e:
                print(f"[AVISO] Erro: {e}")
                continue
        
        if not data:
            print("[ERRO] Nenhuma API disponivel")
            return
        
        try:
            if 'data' not in data or 'categories' not in data['data']:
                print("[ERRO] Estrutura de dados inesperada da API")
                print(f"[DEBUG] Chaves disponiveis: {list(data.keys())}")
                return
            
            categorias = data['data']['categories']
            print(f"[OK] {len(categorias)} categorias principais encontradas")
            
            # Debug: mostra estrutura da primeira categoria
            if categorias:
                print(f"\n[DEBUG] Estrutura da primeira categoria:")
                print(f"  Chaves: {list(categorias[0].keys())}")
                print(f"  Dados: {categorias[0]}")
            print()
            
            # Processa recursivamente cada categoria
            for cat in categorias:
                self._processar_categoria_recursivo(cat, [], 0)
            
            print(f"\n[OK] Total de {len(self.categorias)} registros nivelados criados")
            
        except Exception as e:
            print(f"[ERRO] Falha na extracao: {e}")
            import traceback
            traceback.print_exc()
    
    def _processar_categoria_recursivo(self, cat: Dict, hierarquia: List[Dict], nivel: int):
        """Processa categoria recursivamente e constroi hierarquia nivelada"""
        cat_id = str(cat.get('catid', ''))
        nome = cat.get('name', '')
        
        if not cat_id or not nome:
            return
        
        # Adiciona ao caminho atual
        caminho_atual = hierarquia + [{'id': cat_id, 'nome': nome, 'nivel': nivel}]
        
        # Se tem filhos, processa recursivamente
        children = cat.get('children', [])
        
        if children:
            for child in children:
                self._processar_categoria_recursivo(child, caminho_atual, nivel + 1)
        else:
            # Folha - cria registro nivelado completo
            self._criar_registro_nivelado(caminho_atual)
        
        # Print progresso para nivel 0 e 1
        if nivel <= 1:
            prefix = "  " * nivel
            print(f"{prefix}[N{nivel}] {nome} (ID: {cat_id}) - {len(children)} filhos")
    
    def _criar_registro_nivelado(self, caminho: List[Dict]):
        """Cria registro nivelado a partir do caminho hierarquico"""
        registro = CategoriaShopeeCompleta()
        
        # Preenche cada nivel do caminho
        for item in caminho:
            nivel = item['nivel']
            cat_id = item['id']
            nome = item['nome']
            
            if nivel == 0:
                registro.categoria_id = cat_id
                registro.categoria = nome
            elif nivel == 1:
                registro.subcategoria_id = cat_id
                registro.subcategoria = nome
            elif nivel == 2:
                registro.nivel3_id = cat_id
                registro.nivel3_nome = nome
            elif nivel == 3:
                registro.nivel4_id = cat_id
                registro.nivel4_nome = nome
            elif nivel == 4:
                registro.nivel5_id = cat_id
                registro.nivel5_nome = nome
        
        self.categorias.append(registro)
    
    def salvar_csv_nivelado(self, filename: str = "shopee_categorias_completo_nivelado.csv"):
        """Salva CSV com estrutura nivelada completa"""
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
        
        print(f"\n[INFO] CSV nivelado salvo: {output_path}")
        print(f"       Total de registros: {len(self.categorias)}")
    
    def salvar_json_hierarquico(self, filename: str = "shopee_categorias_arvore.json"):
        """Salva estrutura hierarquica completa em JSON"""
        if not self.arvore:
            print("[AVISO] Nenhuma arvore para salvar")
            return
            
        output_path = OUTPUT_DIR / filename
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(self.arvore, f, ensure_ascii=False, indent=2)
        
        print(f"[INFO] JSON hierarquico salvo: {output_path}")
    
    def salvar_csv_flat(self, filename: str = "shopee_categorias_flat.csv"):
        """Salva todas as categorias em CSV flat com caminho completo"""
        output_path = OUTPUT_DIR / filename
        
        # Coleta todas as categorias unicas
        todas_cats = {}
        for cat in self.categorias:
            if cat.categoria_id:
                todas_cats[cat.categoria_id] = {'id': cat.categoria_id, 'nome': cat.categoria, 'nivel': 0}
            if cat.subcategoria_id:
                todas_cats[cat.subcategoria_id] = {'id': cat.subcategoria_id, 'nome': cat.subcategoria, 'nivel': 1}
            if cat.nivel3_id:
                todas_cats[cat.nivel3_id] = {'id': cat.nivel3_id, 'nome': cat.nivel3_nome, 'nivel': 2}
            if cat.nivel4_id:
                todas_cats[cat.nivel4_id] = {'id': cat.nivel4_id, 'nome': cat.nivel4_nome, 'nivel': 3}
            if cat.nivel5_id:
                todas_cats[cat.nivel5_id] = {'id': cat.nivel5_id, 'nome': cat.nivel5_nome, 'nivel': 4}
        
        with open(output_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['ID', 'NOME', 'NIVEL', 'NIVEL_DESCRICAO'])
            
            for cat in sorted(todas_cats.values(), key=lambda x: (x['nivel'], x['nome'])):
                nivel_desc = ['RAIZ', 'SUBCATEGORIA', '3o NIVEL', '4o NIVEL', '5o NIVEL'][cat['nivel']]
                writer.writerow([cat['id'], cat['nome'], cat['nivel'], nivel_desc])
        
        print(f"[INFO] CSV flat salvo: {output_path}")
        print(f"       Total de categorias unicas: {len(todas_cats)}")
    
    def gerar_resumo(self):
        """Gera resumo estatistico da coleta"""
        if not self.categorias:
            print("[AVISO] Nenhuma categoria coletada")
            return
        
        print("\n" + "=" * 70)
        print("RESUMO DA COLETA")
        print("=" * 70)
        
        # Conta por nivel
        por_nivel = {0: 0, 1: 0, 2: 0, 3: 0, 4: 0}
        categorias_raiz = set()
        
        for cat in self.categorias:
            if cat.categoria_id:
                categorias_raiz.add(cat.categoria_id)
            if cat.subcategoria_id:
                por_nivel[1] += 1
            if cat.nivel3_id:
                por_nivel[2] += 1
            if cat.nivel4_id:
                por_nivel[3] += 1
            if cat.nivel5_id:
                por_nivel[4] += 1
        
        por_nivel[0] = len(categorias_raiz)
        
        print(f"  Categorias raiz:      {por_nivel[0]}")
        print(f"  Subcategorias:        {por_nivel[1]}")
        print(f"  3o nivel:             {por_nivel[2]}")
        print(f"  4o nivel:             {por_nivel[3]}")
        print(f"  5o nivel:             {por_nivel[4]}")
        print(f"  Caminhos completos:   {len(self.categorias)}")
        print("=" * 70)


def main():
    coletor = ColetorCategoriasShopee()
    
    # Extrai categorias
    coletor.extrair_todas_categorias()
    
    if coletor.categorias:
        # Salva em multiplos formatos
        coletor.salvar_csv_nivelado()
        coletor.salvar_csv_flat()
        
        # Gera resumo
        coletor.gerar_resumo()
        
        print("\n[OK] Coleta concluida com sucesso!")
        print(f"[INFO] Arquivos salvos em: {OUTPUT_DIR.absolute()}")
    else:
        print("\n[ERRO] Nenhuma categoria foi coletada")


if __name__ == "__main__":
    main()
