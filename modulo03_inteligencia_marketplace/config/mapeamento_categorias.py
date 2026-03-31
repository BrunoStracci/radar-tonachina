"""
Mapeamento de Categorias - Mercado Livre e Shopee
Referências para categorização automática
"""

from pathlib import Path
from typing import Dict, List
import json

# Caminhos
DADOS_DIR = Path(__file__).parent.parent.parent / "dados"
ML_CATEGORIAS = DADOS_DIR / "ml_categorias_completo.json"
SHOPEE_CATEGORIAS = DADOS_DIR / "shopee_categorias_COMPLETO.json"


class GerenciadorCategorias:
    """Gerencia categorias de múltiplos marketplaces"""
    
    def __init__(self):
        self.categorias_ml = self._carregar_ml()
        self.categorias_shopee = self._carregar_shopee()
    
    def _carregar_ml(self) -> List[Dict]:
        """Carrega categorias Mercado Livre"""
        if ML_CATEGORIAS.exists():
            with open(ML_CATEGORIAS, 'r', encoding='utf-8') as f:
                return json.load(f)
        return []
    
    def _carregar_shopee(self) -> List[Dict]:
        """Carrega categorias Shopee"""
        if SHOPEE_CATEGORIAS.exists():
            with open(SHOPEE_CATEGORIAS, 'r', encoding='utf-8') as f:
                return json.load(f)
        return []
    
    def obter_categorias_ml_para_embedding(self) -> List[Dict]:
        """
        Retorna categorias ML formatadas para embedding
        
        Returns:
            Lista de dicts com:
            - id: ID da categoria
            - nome: Nome da categoria
            - path: Caminho completo
            - texto_embedding: Texto otimizado para embedding
        """
        categorias_formatadas = []
        
        for cat in self.categorias_ml:
            if isinstance(cat, dict) and 'id' in cat:
                texto = self._formatar_texto_ml(cat)
                categorias_formatadas.append({
                    'id': cat['id'],
                    'nome': cat.get('name', ''),
                    'path': cat.get('path_from_root', []),
                    'texto_embedding': texto
                })
        
        return categorias_formatadas
    
    def obter_categorias_shopee_para_embedding(self) -> List[Dict]:
        """
        Retorna categorias Shopee formatadas para embedding
        
        Returns:
            Lista de dicts com:
            - id: ID da categoria
            - nome: Nome da categoria final
            - hierarquia: Hierarquia completa
            - texto_embedding: Texto otimizado para embedding
        """
        categorias_formatadas = []
        
        for cat in self.categorias_shopee:
            texto = self._formatar_texto_shopee(cat)
            hierarquia = self._formatar_hierarquia_shopee(cat)
            
            categorias_formatadas.append({
                'id': cat.get('categoria_final_id', ''),
                'nome': cat.get('categoria_final_nome', ''),
                'hierarquia': hierarquia,
                'categoria': cat.get('categoria', ''),
                'subcategoria': cat.get('subcategoria', ''),
                'nivel3': cat.get('nivel3', ''),
                'nivel4': cat.get('nivel4', ''),
                'nivel5': cat.get('nivel5', ''),
                'texto_embedding': texto
            })
        
        return categorias_formatadas
    
    def _formatar_texto_ml(self, categoria: Dict) -> str:
        """Formata categoria ML para embedding"""
        partes = []
        
        # Nome da categoria
        if 'name' in categoria:
            partes.append(categoria['name'])
        
        # Path completo
        if 'path_from_root' in categoria:
            for item in categoria['path_from_root']:
                if isinstance(item, dict) and 'name' in item:
                    partes.append(item['name'])
        
        return ' | '.join(partes)
    
    def _formatar_texto_shopee(self, categoria: Dict) -> str:
        """Formata categoria Shopee para embedding"""
        partes = []
        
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
    
    def _formatar_hierarquia_shopee(self, categoria: Dict) -> str:
        """Formata hierarquia Shopee como string"""
        partes = []
        
        for nivel in ['categoria', 'subcategoria', 'nivel3', 'nivel4', 'nivel5']:
            if categoria.get(nivel):
                partes.append(categoria[nivel])
        
        return ' > '.join(partes)
    
    def buscar_categoria_ml(self, categoria_id: str) -> Dict:
        """Busca categoria ML por ID"""
        for cat in self.categorias_ml:
            if isinstance(cat, dict) and cat.get('id') == categoria_id:
                return cat
        return {}
    
    def buscar_categoria_shopee(self, categoria_id: str) -> Dict:
        """Busca categoria Shopee por ID"""
        for cat in self.categorias_shopee:
            if str(cat.get('categoria_final_id')) == str(categoria_id):
                return cat
        return {}
    
    def estatisticas(self) -> Dict:
        """Retorna estatísticas das categorias"""
        return {
            'mercado_livre': {
                'total': len(self.categorias_ml),
                'arquivo': str(ML_CATEGORIAS)
            },
            'shopee': {
                'total': len(self.categorias_shopee),
                'arquivo': str(SHOPEE_CATEGORIAS),
                'categorias_principais': len(set(c.get('categoria', '') for c in self.categorias_shopee if c.get('categoria')))
            }
        }


if __name__ == "__main__":
    # Teste
    gerenciador = GerenciadorCategorias()
    
    print("=" * 70)
    print("GERENCIADOR DE CATEGORIAS")
    print("=" * 70)
    
    stats = gerenciador.estatisticas()
    print(f"\nMercado Livre: {stats['mercado_livre']['total']} categorias")
    print(f"Shopee: {stats['shopee']['total']} categorias")
    print(f"  - {stats['shopee']['categorias_principais']} categorias principais")
    
    print("\nExemplo Shopee:")
    shopee_cats = gerenciador.obter_categorias_shopee_para_embedding()
    for cat in shopee_cats[:3]:
        print(f"  ID {cat['id']}: {cat['hierarquia']}")
    
    print("\nExemplo ML:")
    ml_cats = gerenciador.obter_categorias_ml_para_embedding()
    for cat in ml_cats[:3]:
        print(f"  ID {cat['id']}: {cat['nome']}")
