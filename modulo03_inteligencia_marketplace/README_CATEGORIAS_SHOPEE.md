# Categorias Shopee - Integração Completa

## ✅ Integração Realizada

As **1.459 categorias Shopee** foram integradas ao projeto de inteligência de marketplace.

## 📁 Arquivos Criados

### Configuração
1. **`config/categorias_shopee.py`**
   - Funções para carregar e buscar categorias Shopee
   - Formatação de hierarquia
   - Geração de texto para embeddings

2. **`config/mapeamento_categorias.py`**
   - Gerenciador unificado (Shopee + Mercado Livre)
   - 1.459 categorias Shopee
   - 12.223 categorias Mercado Livre
   - Formatação otimizada para ML

### Scripts
3. **`scripts/gerar_embeddings_categorias.py`**
   - Gera embeddings pré-computados
   - Usa Sentence Transformers
   - Acelera categorização automática

### Documentação
4. **`INTEGRACAO_SHOPEE.md`**
   - Guia completo de uso
   - Exemplos de código
   - Estatísticas

## 📊 Dados Disponíveis

### Shopee
```
dados/shopee_categorias_COMPLETO.csv     # 1.459 categorias
dados/shopee_categorias_COMPLETO.json    # Formato JSON
```

### Mercado Livre
```
dados/ml_categorias_completo.json        # 12.223 categorias
```

## 🚀 Como Usar

### 1. Carregar Categorias

```python
from modulo03_inteligencia_marketplace.config.mapeamento_categorias import GerenciadorCategorias

gerenciador = GerenciadorCategorias()

# Estatísticas
stats = gerenciador.estatisticas()
print(f"Shopee: {stats['shopee']['total']} categorias")
print(f"ML: {stats['mercado_livre']['total']} categorias")
```

### 2. Buscar Categoria

```python
# Por ID
cat = gerenciador.buscar_categoria_shopee('100350')
print(cat['hierarquia'])  # "Roupas Femininas > Blusas > Regatas"

# Obter todas para embedding
categorias = gerenciador.obter_categorias_shopee_para_embedding()
```

### 3. Categorização Automática (Opcional)

Para usar categorização automática com ML, instale:

```bash
pip install sentence-transformers
```

Depois execute:

```bash
python modulo03_inteligencia_marketplace/scripts/gerar_embeddings_categorias.py
```

## 📈 Estatísticas Shopee

- **Total**: 1.459 categorias
- **Categorias principais**: 27
- **Hierarquia**: Até 5 níveis
- **Cobertura 3º nível**: 92%
- **Cobertura 4º nível**: 28%

### Top 10 Categorias
1. Casa e Decoração (164)
2. Esportes (128)
3. Beleza (122)
4. Mãe e Bebê (113)
5. Moda Infantil (99)
6. Roupas Femininas (76)
7. Eletrodomésticos (71)
8. Automóveis (64)
9. Computadores (61)
10. Papelaria (56)

## 🔗 Integração com ProdutoUnificado

O schema `ProdutoUnificado` já suporta categorização Shopee:

```python
@dataclass
class CategorizacaoML:
    # Shopee
    categoria_shopee: Optional[str] = None
    categoria_shopee_id: Optional[str] = None
    subcategoria_shopee: Optional[str] = None
    score_shopee: Optional[float] = None
    
    # Mercado Livre
    categoria_ml: Optional[str] = None
    categoria_ml_id: Optional[str] = None
    score_ml: Optional[float] = None
```

## ✅ Status

- [x] Extração de 1.459 categorias via API Shopee
- [x] Criação de arquivos CSV e JSON
- [x] Integração com projeto de inteligência
- [x] Mapeamento unificado Shopee + ML
- [x] Documentação completa
- [ ] Geração de embeddings (requer sentence-transformers)
- [ ] Testes de categorização automática

## 📝 Próximos Passos

Para habilitar categorização automática:

1. Instalar dependências:
   ```bash
   pip install sentence-transformers torch
   ```

2. Gerar embeddings:
   ```bash
   python modulo03_inteligencia_marketplace/scripts/gerar_embeddings_categorias.py
   ```

3. Usar no categorizador ML existente

## 📂 Estrutura de Arquivos

```
modulo03_inteligencia_marketplace/
├── config/
│   ├── categorias_shopee.py          # ✅ Novo
│   └── mapeamento_categorias.py      # ✅ Novo
├── scripts/
│   └── gerar_embeddings_categorias.py # ✅ Novo
├── core/
│   └── produto_unificado.py          # ✅ Já suporta Shopee
└── INTEGRACAO_SHOPEE.md              # ✅ Documentação
```

---

**Integração concluída!** As categorias Shopee estão prontas para uso no projeto de unificação de planilhas e localização de anúncios.
