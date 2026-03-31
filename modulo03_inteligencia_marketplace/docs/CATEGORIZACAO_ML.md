# Categorização Automática ML - Documentação

## Visão Geral

O sistema de categorização automática usa **Machine Learning** para classificar produtos nos taxonomias da **Shopee** e **Mercado Livre**.

**Modelos utilizados:**
- **Sentence Transformer** (`paraphrase-multilingual-mpnet-base-v2`): Análise de texto (título, descrição)
- **CLIP** (`openai/clip-vit-base-patch32`): Análise de imagem (opcional)

---

## Fluxos de Categorização

### 1. Durante Consolidação (Automático)

**Endpoint:** `POST /consolidar`

Categorização automática durante o processo de consolidação de fornecedores.

```json
{
  "arquivos": [...],
  "categorizar": true,  // ← Ativa categorização
  "indexar": true,
  "usar_cache": true
}
```

**Fluxo:**
```
CSV Fornecedor → Consolidação → Categorização ML → Database Vetorial
                                      ↓
                              [Cache Embeddings]
```

**Vantagens:**
- Zero passos extras
- Cache automático de embeddings
- Processamento em lote otimizado

---

### 2. Pós-Consolidação (Endpoint dedicado)

**Endpoint:** `POST /categorizar-lote`

Categoriza produtos já consolidados (ex: após atualização de títulos).

**Request:**
```json
{
  "ids_produtos": ["PROD001", "PROD002"],  // Opcional - se vazio, todos
  "usar_imagem": false,                    // CLIP (mais lento)
  "force_reprocess": false                 // Recalcular mesmo se já categorizado
}
```

**Response:**
```json
{
  "status": "sucesso",
  "total_processado": 150,
  "categorizados": 148,
  "requerem_revisao": 12,
  "taxa_sucesso": 98.7,
  "produtos": [
    {
      "id_interno": "PROD001",
      "titulo": "Smartphone Samsung Galaxy",
      "categoria_shopee": "Celulares e Telefones > Smartphones",
      "score_shopee": 87.5,
      "categoria_ml": "Celulares e Telefones",
      "score_ml": 92.1,
      "requer_revisao": false,
      "metodo": "sentence_transformer"
    }
  ],
  "tempo_segundos": 45.2,
  "timestamp": "2026-03-31T18:00:00"
}
```

---

## Como Funciona (Técnico)

### 1. Embeddings de Categorias (Pré-computados)

Antes de categorizar produtos, o sistema gera embeddings para **todas as categorias**:

```python
# Categorias Shopee (~2000) + ML (~1500)
embeddings_shopee = modelo.encode(categorias_shopee)
embeddings_ml = modelo.encode(categorias_ml)

# Salva em cache (pickle)
cache_categorias.save({
    "shopee": embeddings_shopee,
    "ml": embeddings_ml
})
```

### 2. Categorização de Produto

Para cada produto:

```python
# 1. Gera embedding do texto do produto
texto = produto.texto_para_embedding()  # Título + descrição
embedding_produto = modelo.encode(texto)

# 2. Calcula similaridade coseno com todas as categorias
similaridades_shopee = cosine_similarity(
    embedding_produto, 
    embeddings_shopee
)

# 3. Seleciona top-K categorias
categoria = categorias[argmax(similaridades)]
score = max(similaridades) * 100  # 0-100%
```

### 3. Cache de Produtos

Embeddings de produtos são cacheados para evitar reprocessamento:

```python
cache_embeddings.salvar_embedding_texto(
    texto=produto.titulo,
    embedding=embedding_produto,
    modelo="paraphrase-multilingual-mpnet-base-v2"
)
```

---

## Score e Qualidade

### Cálculo do Score

- **Similaridade coseno**: `0-100%`
- **Score médio**: `(shopee + ml) / 2`
- **Flag revisão**: `score_medio < 70%`

### Métricas de Qualidade

| Métrica | Descrição | Target |
|---------|-----------|--------|
| Taxa de Sucesso | Produtos categorizados / Total | > 95% |
| Taxa de Revisão | Produtos com score < 70 / Total | < 15% |
| Tempo por Produto | Médio de processamento | < 500ms |
| Cache Hit Rate | Reuso de embeddings | > 80% |

---

## Endpoints da API

### POST /consolidar
Consolida e categoriza em um único passo.

**Auth:** Admin
**Rate Limit:** 10/hour

### POST /categorizar-lote
Categoriza produtos já consolidados.

**Auth:** Admin
**Rate Limit:** 30/hour

### GET /categorias/{marketplace}
Lista todas as categorias disponíveis.

**Marketplaces:** `shopee`, `mercado_livre`

### GET /estatisticas
Retorna métricas do sistema de categorização.

---

## Exemplos de Uso

### Categorizar Todos os Produtos

```bash
curl -X POST http://localhost:8000/categorizar-lote \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "usar_imagem": false
  }'
```

### Categorizar Produtos Específicos com CLIP

```bash
curl -X POST http://localhost:8000/categorizar-lote \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "ids_produtos": ["PROD001", "PROD002"],
    "usar_imagem": true,
    "force_reprocess": true
  }'
```

### Ver Estatísticas

```bash
curl http://localhost:8000/estatisticas
```

---

## Troubleshooting

### "Nenhum produto para categorizar"
- Verifique se há produtos consolidados: `GET /produtos`
- Use `force_reprocess: true` para recategorizar

### Scores baixos (< 50%)
- Verifique se títulos estão completos
- Considere usar `usar_imagem: true`
- Revise manualmente produtos marcados

### Timeout em lotes grandes
- Processe em batches menores usando `ids_produtos`
- Desative CLIP (`usar_imagem: false`)
- Aumente workers da API

---

## Arquitetura

```
┌─────────────────┐
│   API Layer     │  ← FastAPI (/categorizar-lote)
└────────┬────────┘
         │
┌────────▼────────┐
│  Categorizador  │  ← CategorizadorMLV2
│    ML V2        │
└────────┬────────┘
         │
    ┌────┴────┐
    │         │
┌───▼───┐  ┌──▼────┐
│ Texto │  │ Imagem│  ← Modelos ML
│ (ST)  │  │ (CLIP)│
└───┬───┘  └──┬────┘
    │         │
┌───▼─────────▼───┐
│  Cache System   │  ← Embeddings persistentes
│  (SQLite)       │
└─────────────────┘
```

---

## Referências

- **Código:** `services/categorizador_ml_v2.py`
- **Pipeline:** `services/pipeline_consolidacao.py:142-157`
- **Cache:** `adapters/database/cache_embeddings.py:476-550`
- **Models:** `core/produto_unificado.py:100-126`
