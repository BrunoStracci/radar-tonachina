"""
Categorias Shopee - Referência Completa
Gerado automaticamente a partir da API oficial Shopee
Total: 1459 categorias
"""

import json
from pathlib import Path
from typing import Dict, List

# Caminho para o arquivo de categorias completo
CATEGORIAS_JSON = Path(__file__).parent.parent.parent / "dados" / "shopee_categorias_COMPLETO.json"
CATEGORIAS_CSV = Path(__file__).parent.parent.parent / "dados" / "shopee_categorias_COMPLETO.csv"


def carregar_categorias_shopee() -> List[Dict]:
    """Carrega categorias Shopee do JSON"""
    if CATEGORIAS_JSON.exists():
        with open(CATEGORIAS_JSON, 'r', encoding='utf-8') as f:
            return json.load(f)
    return []


def obter_categorias_principais() -> List[str]:
    """Retorna lista de categorias principais únicas"""
    categorias = carregar_categorias_shopee()
    principais = set()
    for cat in categorias:
        if cat.get('categoria'):
            principais.add(cat['categoria'])
    return sorted(list(principais))


def obter_hierarquia_completa(categoria_id: str) -> Dict:
    """Retorna hierarquia completa de uma categoria pelo ID"""
    categorias = carregar_categorias_shopee()
    for cat in categorias:
        if str(cat.get('categoria_final_id')) == str(categoria_id):
            return cat
    return {}


def buscar_categoria_por_nome(nome: str) -> List[Dict]:
    """Busca categorias por nome (case-insensitive)"""
    categorias = carregar_categorias_shopee()
    nome_lower = nome.lower()
    resultados = []
    
    for cat in categorias:
        # Busca em todos os níveis
        if (nome_lower in cat.get('categoria', '').lower() or
            nome_lower in cat.get('subcategoria', '').lower() or
            nome_lower in cat.get('nivel3', '').lower() or
            nome_lower in cat.get('nivel4', '').lower() or
            nome_lower in cat.get('nivel5', '').lower() or
            nome_lower in cat.get('categoria_final_nome', '').lower()):
            resultados.append(cat)
    
    return resultados


def formatar_hierarquia(categoria: Dict) -> str:
    """Formata hierarquia de categoria como string"""
    partes = []
    
    if categoria.get('categoria'):
        partes.append(categoria['categoria'])
    if categoria.get('subcategoria'):
        partes.append(categoria['subcategoria'])
    if categoria.get('nivel3'):
        partes.append(categoria['nivel3'])
    if categoria.get('nivel4'):
        partes.append(categoria['nivel4'])
    if categoria.get('nivel5'):
        partes.append(categoria['nivel5'])
    
    return ' > '.join(partes)


def obter_texto_para_embedding(categoria: Dict) -> str:
    """Gera texto otimizado para embedding de categoria"""
    partes = []
    
    # Adiciona hierarquia completa
    if categoria.get('categoria'):
        partes.append(f"Categoria: {categoria['categoria']}")
    if categoria.get('subcategoria'):
        partes.append(f"Subcategoria: {categoria['subcategoria']}")
    if categoria.get('nivel3'):
        partes.append(f"Tipo: {categoria['nivel3']}")
    if categoria.get('nivel4'):
        partes.append(f"Subtipo: {categoria['nivel4']}")
    if categoria.get('nivel5'):
        partes.append(f"Especificação: {categoria['nivel5']}")
    
    return ' | '.join(partes)


# Estatísticas
TOTAL_CATEGORIAS = 1459
CATEGORIAS_PRINCIPAIS = 27

# Top categorias principais
TOP_CATEGORIAS = [
    "Casa e Decoração",
    "Esportes e Atividades ao Ar Livre",
    "Beleza",
    "Mãe e Bebê",
    "Moda Infantil",
    "Roupas Femininas",
    "Eletrodomésticos",
    "Automóveis",
    "Computadores e Acessórios",
    "Papelaria"
]


if __name__ == "__main__":
    # Testes
    print(f"Total de categorias: {len(carregar_categorias_shopee())}")
    print(f"\nCategorias principais ({len(obter_categorias_principais())}):")
    for cat in obter_categorias_principais()[:10]:
        print(f"  - {cat}")
    
    print("\nExemplo de busca por 'roupas':")
    resultados = buscar_categoria_por_nome("roupas")
    for r in resultados[:5]:
        print(f"  - ID {r['categoria_final_id']}: {formatar_hierarquia(r)}")
