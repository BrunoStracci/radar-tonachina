# Relatório de Extração - Categorias Shopee

## Resumo da Execução

**Data:** 30/03/2026  
**URL Alvo:** https://seller.shopee.com.br/edu/category-guide/  
**Total de Páginas:** 92 (segundo a interface do site)

---

## Resultado Obtido

### Categorias Extraídas
- **Total de categorias únicas:** 16
- **Categorias principais:** 1 (Roupas Femininas)
- **Arquivo CSV:** `dados/shopee_categorias_exploracao.csv`

### Estrutura dos Dados
```
CATEGORIA           | SUBCATEGORIA         | 3O_NIVEL               | ID
--------------------|----------------------|------------------------|--------
Roupas Femininas    | Blusas               | Regatas                | 100350
Roupas Femininas    | Blusas               | Top faixa e Croppeds   | 100351
Roupas Femininas    | Blusas               | Camisetas              | 100352
Roupas Femininas    | Blusas               | Camisas e Blusas       | 100353
Roupas Femininas    | Blusas               | Camisas Polo           | 100354
Roupas Femininas    | Blusas               | Body                   | 100355
Roupas Femininas    | Blusas               | Outros                 | 100356
Roupas Femininas    | Calças e Leggings    | Leggings e Treggings   | 100357
Roupas Femininas    | Calças e Leggings    | Calças                 | 100358
Roupas Femininas    | Calças e Leggings    | Outros                 | 100359
Roupas Femininas    | Shorts               | Shorts                 | 100360
Roupas Femininas    | Shorts               | Short saia             | 100361
Roupas Femininas    | Shorts               | Outros                 | 100362
Roupas Femininas    | Saias                | -                      | 100102
Roupas Femininas    | Jeans                | -                      | 100103
Roupas Femininas    | Vestidos             | -                      | 100104
```

---

## Limitações Encontradas

### 1. Navegação de Páginas
- **Problema:** A paginação mostra "92 páginas" mas todas retornam o mesmo conteúdo (16 categorias de Roupas Femininas)
- **Testes realizados:**
  - Clique em botões numéricos da paginação
  - Clique em botão "Next"
  - JavaScript injection para navegação
  - Mudança de itens por página (16→32→48)
- **Resultado:** Nenhuma mudança no conteúdo da tabela

### 2. Proteções do Site
- APIs da Shopee retornam 403/404 (acesso negado)
- O site pode requerer:
  - Autenticação de vendedor
  - Tokens de sessão específicos
  - Headers HTTP específicos
  - Cookies de autenticação

### 3. Estrutura da Página
- A tabela de dados (`shopee-table__body`) contém apenas 16 linhas
- A paginação existe no DOM mas pode ser apenas visual/placeholders
- O conteúdo real pode ser carregado via AJAX com autenticação

---

## Tentativas Realizadas

### Scrapers Criados
1. `scraper_shopee_guia.py` - Primeira versão básica
2. `scraper_shopee_DEFINITIVO.py` - Versão com seletores corretos
3. `scraper_shopee_multistrategia.py` - Múltiplas estratégias de navegação
4. `scraper_shopee_exploracao.py` - Exploração com filtros
5. `extrator_shopee_api_v2.py` - Tentativa via API pública

### Diagnósticos
- `diagnostico_shopee.py` - Estrutura da página
- `diagnostico_completo.py` - Análise completa do DOM
- `diagnostico_paginacao.py` - Foco na paginação

---

## Alternativas Sugeridas

### Opção 1: API Oficial Shopee (Recomendada)
Solicitar acesso à API oficial de parceiros da Shopee:
- Documentação: https://open.shopee.com/
- Endpoint provável: `/api/v3/category/get_category_list`
- Requer autenticação OAuth de vendedor

### Opção 2: Acesso Manual
1. Acessar https://seller.shopee.com.br/edu/category-guide/ com login de vendedor
2. Exportar dados manualmente (se houver opção de exportação)
3. Ou usar extensão de browser para extrair tabela

### Opção 3: Parceria com Shopee
- Solicitar acesso direto à base de dados de categorias
- Requer contrato/comercial com Shopee

### Opção 4: Coleta Incremental
- Monitorar o site periodicamente
- Salvar novas categorias quando aparecerem
- Construir base de dados ao longo do tempo

---

## Conclusão

O scraping automatizado das 92 páginas do Guia de Categorias Shopee **não foi possível** devido a proteções do site e possível necessidade de autenticação.

**Obtivemos apenas 16 categorias** (todas de "Roupas Femininas") das 1400+ esperadas.

Para obter a lista completa de categorias, é necessário usar a API oficial com credenciais de vendedor ou explorar outras fontes de dados.

---

## Arquivos Gerados

- `dados/shopee_categorias_exploracao.csv` - Resultado final (16 categorias)
- `dados/shopee_categorias.csv` - Versão anterior com tentativas
- `scripts/` - Múltiplos scrapers de teste
