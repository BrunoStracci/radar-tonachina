#!/usr/bin/env python3
"""
Coletor de Categorias Shopee - Extrai hierarquia completa (5 níveis) + IDs
Similar ao coletor do Mercado Livre
Fonte: API Shopee Brasil
"""

import requests
import json
import csv
from pathlib import Path
from typing import List, Dict, Any
from dataclasses import dataclass, asdict

OUTPUT_DIR = Path("dados")
OUTPUT_DIR.mkdir(exist_ok=True)

# API endpoints Shopee
SHOPEE_CATEGORY_API = "https://shopee.com.br/api/v4/pages/get_category_tree"
SHOPEE_CATEGORY_DETAIL = "https://shopee.com.br/api/v4/category/get_categories"


@dataclass
class CategoriaShopee:
    id: str
    nome: str
    nivel: int
    parent_id: str = ""
    caminho: str = ""
    url: str = ""
    
    def to_dict(self):
        return asdict(self)


class ColetorCategoriasShopee:
    def __init__(self):
        self.categorias: List[CategoriaShopee] = []
        self.hierarquia: List[Dict] = []
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'application/json',
            'Accept-Language': 'pt-BR,pt;q=0.9,en;q=0.8',
            'Referer': 'https://shopee.com.br/',
            'X-Requested-With': 'XMLHttpRequest'
        })
    
    def extrair_todas_categorias(self) -> List[CategoriaShopee]:
        """Extrai hierarquia completa de categorias da Shopee"""
        print("=" * 60)
        print("COLETOR DE CATEGORIAS SHOPEE")
        print("=" * 60)
        print("\n🌐 Obtendo hierarquia completa...\n")
        
        try:
            # Tenta API pública primeiro
            response = self.session.get(SHOPEE_CATEGORY_API, timeout=30)
            
            if response.status_code == 200:
                data = response.json()
                if 'data' in data and 'category_list' in data['data']:
                    print(f"✅ API respondida com sucesso")
                    return self._processar_arvore_api(data['data']['category_list'])
            
            print(f"⚠️ API retornou status {response.status_code}")
            print("🔄 Tentando método alternativo...")
            return self._extrair_via_api_categorias()
            
        except Exception as e:
            print(f"❌ Erro na API principal: {e}")
            print("🔄 Tentando método alternativo...")
            return self._extrair_via_api_categorias()
    
    def _processar_arvore_api(self, categorias: List[Dict], parent_id: str = "", nivel: int = 0, caminho: str = "") -> List[CategoriaShopee]:
        """Processa árvore recursivamente"""
        resultado = []
        
        for cat in categorias:
            cat_id = str(cat.get('catid', ''))
            nome = cat.get('name', '')
            
            # Constrói caminho hierárquico
            novo_caminho = f"{caminho} > {nome}" if caminho else nome
            
            # Cria objeto categoria
            categoria = CategoriaShopee(
                id=cat_id,
                nome=nome,
                nivel=nivel,
                parent_id=parent_id,
                caminho=novo_caminho,
                url=f"https://shopee.com.br/{nome.replace(' ', '-')}--{cat_id}"
            )
            
            resultado.append(categoria)
            self.categorias.append(categoria)
            
            # Processa filhos recursivamente (subcategorias)
            children = cat.get('children', [])
            if children:
                print(f"  {'  ' * nivel}📁 {nome} (ID: {cat_id}) -> {len(children)} subcategorias")
                filhos = self._processar_arvore_api(children, cat_id, nivel + 1, novo_caminho)
                resultado.extend(filhos)
            else:
                print(f"  {'  ' * nivel}📄 {nome} (ID: {cat_id})")
        
        return resultado
    
    def _extrair_via_api_categorias(self) -> List[CategoriaShopee]:
        """Método alternativo usando API de categorias"""
        try:
            response = self.session.get(
                "https://shopee.com.br/api/v4/official_shop/get_categories",
                timeout=30
            )
            
            if response.status_code == 200:
                data = response.json()
                if 'data' in data and 'categories' in data['data']:
                    return self._processar_arvore_api(data['data']['categories'])
            
            print("⚠️ APIs não disponíveis")
            return []
            
        except Exception as e:
            print(f"❌ Erro método alternativo: {e}")
            return []
    
    def salvar_json(self, filename: str = "shopee_categorias_hierarquia_completa.json"):
        """Salva estrutura hierárquica em JSON"""
        output_path = OUTPUT_DIR / filename
        
        # Estrutura hierárquica aninhada
        estrutura = self._construir_arvore_aninhada()
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(estrutura, f, ensure_ascii=False, indent=2)
        
        print(f"\n💾 JSON hierárquico salvo: {output_path}")
        print(f"   Total de categorias: {len(self.categorias)}")
    
    def salvar_csv_flat(self, filename: str = "shopee_categorias_flat.csv"):
        """Salva lista plana em CSV com todos os níveis"""
        output_path = OUTPUT_DIR / filename
        
        # Ordena por nível e depois por ID
        categorias_ordenadas = sorted(
            self.categorias, 
            key=lambda x: (x.nivel, x.id)
        )
        
        with open(output_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow([
                'ID', 'NOME', 'NIVEL', 'NIVEL_NOME', 'PARENT_ID', 
                'CAMINHO_COMPLETO', 'URL'
            ])
            
            for cat in categorias_ordenadas:
                nivel_nome = ['RAIZ', 'SUBCATEGORIA', '3º NIVEL', '4º NIVEL', '5º NIVEL'][min(cat.nivel, 4)]
                writer.writerow([
                    cat.id, cat.nome, cat.nivel, nivel_nome,
                    cat.parent_id, cat.caminho, cat.url
                ])
        
        print(f"💾 CSV plano salvo: {output_path}")
    
    def salvar_csv_nivelado(self, filename: str = "shopee_categorias_nivelado.csv"):
        """Salva CSV com estrutura nivelada (similar ao ML)"""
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
            
            # Agrupa por categoria raiz
            cats_raiz = [c for c in self.categorias if c.nivel == 0]
            
            for raiz in cats_raiz:
                self._escrever_linhas_nivelado(writer, raiz)
        
        print(f"💾 CSV nivelado salvo: {output_path}")
    
    def _escrever_linhas_nivelado(self, writer, raiz):
        """Escreve linhas niveladas para uma categoria raiz"""
        # Busca todos os caminhos possíveis a partir desta raiz
        filhos = [c for c in self.categorias if c.parent_id == raiz.id]
        
        if not filhos:
            # Categoria sem subcategorias
            writer.writerow([raiz.id, raiz.nome, '', '', '', '', '', '', '', ''])
            return
        
        for filho in filhos:
            netos = [c for c in self.categorias if c.parent_id == filho.id]
            
            if not netos:
                writer.writerow([
                    raiz.id, raiz.nome,
                    filho.id, filho.nome,
                    '', '', '', '', '', ''
                ])
            else:
                for neto in netos:
                    bisnetos = [c for c in self.categorias if c.parent_id == neto.id]
                    
                    if not bisnetos:
                        writer.writerow([
                            raiz.id, raiz.nome,
                            filho.id, filho.nome,
                            neto.id, neto.nome,
                            '', '', '', ''
                        ])
                    else:
                        for bisneto in bisnetos:
                            tataranetos = [c for c in self.categorias if c.parent_id == bisneto.id]
                            
                            if not tataranetos:
                                writer.writerow([
                                    raiz.id, raiz.nome,
                                    filho.id, filho.nome,
                                    neto.id, neto.nome,
                                    bisneto.id, bisneto.nome,
                                    '', ''
                                ])
                            else:
                                for tataraneto in tataranetos:
                                    writer.writerow([
                                        raiz.id, raiz.nome,
                                        filho.id, filho.nome,
                                        neto.id, neto.nome,
                                        bisneto.id, bisneto.nome,
                                        tataraneto.id, tataraneto.nome
                                    ])
    
    def _construir_arvore_aninhada(self) -> List[Dict]:
        """Constrói estrutura em árvore aninhada"""
        # Mapeia por ID para fácil acesso
        cat_dict = {c.id: c.to_dict() for c in self.categorias}
        
        # Adiciona lista de filhos
        for c in self.categorias:
            cat_dict[c.id]['subcategorias'] = []
        
        # Constrói relações pai-filho
        raizes = []
        for c in self.categorias:
            if c.parent_id and c.parent_id in cat_dict:
                cat_dict[c.parent_id]['subcategorias'].append(cat_dict[c.id])
            elif c.nivel == 0:
                raizes.append(cat_dict[c.id])
        
        return raizes
    
    def gerar_resumo(self):
        """Gera resumo da coleta"""
        print("\n" + "=" * 60)
        print("RESUMO DA COLETA")
        print("=" * 60)
        
        por_nivel = {}
        for cat in self.categorias:
            por_nivel[cat.nivel] = por_nivel.get(cat.nivel, 0) + 1
        
        for nivel in sorted(por_nivel.keys()):
            nome_nivel = ['RAIZ', 'SUBCATEGORIA', '3º NIVEL', '4º NIVEL', '5º NIVEL'][min(nivel, 4)]
            print(f"  Nível {nivel} ({nome_nivel}): {por_nivel[nivel]} categorias")
        
        print(f"\n  TOTAL: {len(self.categorias)} categorias")
        print("=" * 60)


def main():
    coletor = ColetorCategoriasShopee()
    
    # Extrai categorias
    coletor.extrair_todas_categorias()
    
    if coletor.categorias:
        # Salva em múltiplos formatos
        coletor.salvar_json()
        coletor.salvar_csv_flat()
        coletor.salvar_csv_nivelado()
        
        # Gera resumo
        coletor.gerar_resumo()
        
        print("\n✅ Coleta concluída com sucesso!")
        print(f"📁 Arquivos salvos em: {OUTPUT_DIR}")
    else:
        print("\n❌ Nenhuma categoria foi coletada")
        print("   Verifique sua conexão com a internet")


if __name__ == "__main__":
    main()
