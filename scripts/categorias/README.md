# Scripts - Categorias de Marketplaces

## 🎯 Scripts Principais

### Shopee
**`extrator_shopee_completo.py`** - Extrator oficial via API
- Extrai **1.459 categorias** da API oficial Shopee
- API: `https://seller.shopee.com.br/help/api/v3/global_category/list/`
- Gera: `dados/categorias/shopee_categorias_COMPLETO.csv` e `.json`
- **USAR ESTE** para atualizar categorias Shopee

```bash
python scripts/categorias/extrator_shopee_completo.py
```

### Mercado Livre
**`extrair_categorias_ml_api.py`** - Extrator oficial via API
- Extrai **12.223 categorias** da API oficial ML
- API: `https://api.mercadolibre.com/sites/MLB/categories`
- Gera: `dados/categorias/ml_categorias_completo.json`
- **USAR ESTE** para atualizar categorias ML

```bash
python scripts/categorias/extrair_categorias_ml_api.py
```

## 📊 Saída dos Scripts

### Shopee
```
======================================================================
EXTRATOR COMPLETO - API SHOPEE
======================================================================

[PÁGINA 1]
[INFO] Total de categorias: 1459
[OK] 100 categorias extraídas

...

[OK] Todas as 1459 categorias extraídas!
[OK] CSV salvo: dados/categorias/shopee_categorias_COMPLETO.csv
[OK] JSON salvo: dados/categorias/shopee_categorias_COMPLETO.json
```

### Mercado Livre
```
Extraindo categorias do Mercado Livre...
Total de categorias: 12223
Salvo em: dados/categorias/ml_categorias_completo.json
```

## 🔄 Quando Executar

Execute estes scripts quando:
- Shopee/ML adicionar novas categorias
- Precisar atualizar a base de dados
- Houver mudanças na estrutura de categorias

**Frequência recomendada**: Mensal ou quando houver atualizações conhecidas

## ⚙️ Dependências

```bash
pip install requests
```

Shopee não requer autenticação (API pública de categorias)
ML não requer autenticação (API pública de categorias)

## 📝 Notas

- Scripts antigos de scraping estão em `../temp/`
- Estes são os **únicos scripts oficiais** para categorias
- Não use scrapers antigos (eram tentativas antes de descobrir as APIs)
