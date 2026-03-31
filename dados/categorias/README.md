# Dados - Categorias de Marketplaces

## 📊 Arquivos Principais

### Shopee (1.459 categorias)
- **`shopee_categorias_COMPLETO.csv`** - CSV com hierarquia completa
  - Colunas: CATEGORIA | SUBCATEGORIA | 3O_NIVEL | 4O_NIVEL | 5O_NIVEL | ID_CATEGORIA
  - 1.459 linhas (1 header + 1.458 categorias)
  - Hierarquia até 5 níveis
  
- **`shopee_categorias_COMPLETO.json`** - JSON estruturado
  - Formato completo com todos os metadados
  - Inclui hierarquia path completa

### Mercado Livre (12.223 categorias)
- **`ml_categorias_completo.json`** - JSON completo da API ML
  - 12.223 categorias
  - Estrutura hierárquica com path_from_root
  
- **`mercado_livre_categorias_completo.json`** - Versão alternativa
  - Mesmo conteúdo, formato ligeiramente diferente

## 🔄 Como Foram Gerados

### Shopee
Extraído via API oficial:
```bash
python scripts/categorias/extrator_shopee_completo.py
```

API: `https://seller.shopee.com.br/help/api/v3/global_category/list/`

### Mercado Livre
Extraído via API oficial:
```bash
python scripts/categorias/extrair_categorias_ml_api.py
```

API: `https://api.mercadolibre.com/sites/MLB/categories`

## 📈 Estatísticas

### Shopee
- **Total**: 1.459 categorias
- **Categorias principais**: 27
- **Com 3º nível**: 92%
- **Com 4º nível**: 28%
- **Com 5º nível**: 0,5%

**Top 10:**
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

### Mercado Livre
- **Total**: 12.223 categorias
- Estrutura hierárquica profunda
- IDs alfanuméricos (ex: MLB1051, MLB5672)

## 🔗 Integração

Estes arquivos são usados em:
- **`modulo03_inteligencia_marketplace/config/mapeamento_categorias.py`**
  - Carrega e gerencia categorias de ambos marketplaces
  - Formata para embeddings ML
  - Funções de busca e consulta

## 📝 Formato dos Dados

### Shopee CSV
```csv
CATEGORIA,SUBCATEGORIA,3O_NIVEL,4O_NIVEL,5O_NIVEL,ID_CATEGORIA
Roupas Femininas,Blusas,Regatas,,,100350
Roupas Femininas,Blusas,Top faixa e Croppeds,,,100351
```

### Shopee JSON
```json
{
  "categoria": "Roupas Femininas",
  "subcategoria": "Blusas",
  "nivel3": "Regatas",
  "nivel4": "",
  "nivel5": "",
  "categoria_final_id": "100350",
  "categoria_final_nome": "Regatas"
}
```

### ML JSON
```json
{
  "id": "MLB1051",
  "name": "Celulares e Telefones",
  "path_from_root": [
    {"id": "MLB1051", "name": "Celulares e Telefones"}
  ]
}
```

## ⚠️ Importante

- **NÃO EDITAR** estes arquivos manualmente
- Para atualizar, execute os scripts de extração
- Arquivos antigos/temporários estão em `../temp/`
- Estes são os arquivos **oficiais** usados pelo sistema
