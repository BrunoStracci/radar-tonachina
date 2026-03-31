# Dados - Arquivos Temporários

## 📁 Conteúdo

Esta pasta contém arquivos temporários, de debug e versões antigas que foram substituídas por versões finais.

## 🗑️ Arquivos Aqui

### Shopee (versões antigas/testes)
- `shopee_categorias.csv` - Versão antiga (258 categorias via busca)
- `shopee_categorias_busca.csv` - Teste de extração por busca
- `shopee_categorias_exploracao.csv` - Teste de exploração
- `shopee_categorias_final.csv` - Versão incompleta
- `shopee_categorias_guia_completo.csv` - Versão antiga
- `shopee_*.html` - Arquivos de debug HTML
- `shopee_*.json` - Versões parciais/debug
- `diagnostico_*.json` - Arquivos de diagnóstico

### Outros
- Arquivos de progresso de scraping
- Dumps HTML para análise
- JSONs parciais de testes

## ✅ Arquivos Oficiais

Os arquivos **oficiais e atualizados** estão em:
```
dados/categorias/
├── shopee_categorias_COMPLETO.csv    (1.459 categorias)
├── shopee_categorias_COMPLETO.json   (1.459 categorias)
└── ml_categorias_completo.json       (12.223 categorias)
```

## 🗑️ Limpeza

Estes arquivos podem ser **deletados com segurança** após validação de que os arquivos oficiais estão corretos.

Para limpar:
```powershell
Remove-Item dados\temp\* -Force
```

## 📝 Histórico

Estes arquivos foram gerados durante:
1. Tentativas de scraping via navegação de páginas (não funcionou)
2. Testes de busca por termos (parcial - 258 categorias)
3. Diagnósticos de estrutura da página
4. Antes de descobrir a API oficial

**Solução final**: API REST oficial da Shopee que retorna todas as 1.459 categorias
