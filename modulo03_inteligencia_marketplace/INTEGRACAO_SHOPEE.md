# Integração de Categorias Shopee

## Resumo

Integração completa das **1.459 categorias Shopee** ao projeto de inteligência de marketplace.

## Arquivos Criados

### 1. Configuração de Categorias
- **`config/categorias_shopee.py`**: Módulo de referência para categorias Shopee
  - Funções de busca e consulta
  - Formatação de hierarquia
  - Geração de texto para embeddings

### 2. Mapeamento Unificado
- **`config/mapeamento_categorias.py`**: Gerenciador unificado de categorias
  - Suporta Mercado Livre (12.223 categorias)
  - Suporta Shopee (1.459 categorias)
  - Formatação otimizada para embeddings
  - Funções de busca por ID

### 3. Geração de Embeddings
- **`scripts/gerar_embeddings_categorias.py`**: Script para pré-computar embeddings
  - Usa Sentence Transformers (paraphrase-multilingual-mpnet-base-v2)
  - Gera embeddings de 384 dimensões
  - Salva em formato JSON otimizado

## Estrutura de Dados Shopee

```python
{
  'id': '100350',
  'nome': 'Regatas',
  'hierarquia': 'Roupas Femininas > Blusas > Regatas',
  'categoria': 'Roupas Femininas',
  'subcategoria': 'Blusas',
  'nivel3': 'Regatas',
  'nivel4': '',
  'nivel5': '',
  'texto_embedding': 'Categoria: Roupas Femininas | Subcategoria: Blusas | Tipo: Regatas'
}
```

## Integração com ProdutoUnificado

O schema `ProdutoUnificado` já possui suporte completo para categorização Shopee:

```python
@dataclass
class CategorizacaoML:
    # Shopee
    categoria_shopee: Optional[str] = None
    categoria_shopee_id: Optional[str] = None
    subcategoria_shopee: Optional[str] = None
    subcategoria_shopee_id: Optional[str] = None
    score_shopee: Optional[float] = None  # 0-100
    
    # Mercado Livre
    categoria_ml: Optional[str] = None
    categoria_ml_id: Optional[str] = None
    subcategoria_ml: Optional[str] = None
    subcategoria_ml_id: Optional[str] = None
    score_ml: Optional[float] = None  # 0-100
```

## Como Usar

### 1. Gerar Embeddings (primeira vez)

```bash
cd modulo03_inteligencia_marketplace
python scripts/gerar_embeddings_categorias.py
```

Isso criará:
- `dados/shopee_categorias_embeddings.json` (1.459 categorias)
- `dados/ml_categorias_embeddings.json` (1.000 categorias top)

### 2. Usar no Categorizador

```python
from modulo03_inteligencia_marketplace.config.mapeamento_categorias import GerenciadorCategorias

# Carrega gerenciador
gerenciador = GerenciadorCategorias()

# Obtém categorias para embedding
categorias_shopee = gerenciador.obter_categorias_shopee_para_embedding()
categorias_ml = gerenciador.obter_categorias_ml_para_embedding()

# Busca categoria específica
cat_shopee = gerenciador.buscar_categoria_shopee('100350')
print(cat_shopee['hierarquia'])  # "Roupas Femininas > Blusas > Regatas"

# Estatísticas
stats = gerenciador.estatisticas()
print(f"Shopee: {stats['shopee']['total']} categorias")
print(f"ML: {stats['mercado_livre']['total']} categorias")
```

### 3. Categorização Automática

O categorizador ML já está preparado para usar ambos os marketplaces:

```python
from modulo03_inteligencia_marketplace.services.categorizador_ml import CategorizadorML
from modulo03_inteligencia_marketplace.core.produto_unificado import ProdutoUnificado

# Inicializa categorizador
categorizador = CategorizadorML()

# Categoriza produto
produto = ProdutoUnificado(...)
categorizacao, candidatos = categorizador.categorizar_produto(produto)

# Resultado
print(f"Shopee: {categorizacao.categoria_shopee} (score: {categorizacao.score_shopee})")
print(f"ML: {categorizacao.categoria_ml} (score: {categorizacao.score_ml})")
```

## Estatísticas

### Shopee
- **Total**: 1.459 categorias
- **Categorias principais**: 27
- **Hierarquia**: Até 5 níveis
- **Cobertura**: 92% com 3º nível, 28% com 4º nível

### Top 10 Categorias Shopee
1. Casa e Decoração (164)
2. Esportes e Atividades ao Ar Livre (128)
3. Beleza (122)
4. Mãe e Bebê (113)
5. Moda Infantil (99)
6. Roupas Femininas (76)
7. Eletrodomésticos (71)
8. Automóveis (64)
9. Computadores e Acessórios (61)
10. Papelaria (56)

### Mercado Livre
- **Total**: 12.223 categorias
- **Embeddings gerados**: 1.000 (top categorias)

## Arquivos de Dados

```
dados/
├── shopee_categorias_COMPLETO.csv      # CSV com hierarquia completa
├── shopee_categorias_COMPLETO.json     # JSON com todos os dados
├── shopee_categorias_embeddings.json   # Embeddings pré-computados
├── ml_categorias_completo.json         # Categorias ML completas
└── ml_categorias_embeddings.json       # Embeddings ML
```

## Próximos Passos

1. ✅ Categorias Shopee integradas
2. ✅ Mapeamento unificado criado
3. ✅ Script de geração de embeddings
4. ⏳ Executar geração de embeddings
5. ⏳ Testar categorização automática
6. ⏳ Ajustar pesos e thresholds

## Notas Técnicas

- **Modelo**: paraphrase-multilingual-mpnet-base-v2
- **Dimensões**: 384
- **Similaridade**: Coseno (0-100)
- **Threshold recomendado**: 70 (scores abaixo requerem revisão)
