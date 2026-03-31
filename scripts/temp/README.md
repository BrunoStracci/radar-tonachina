# Scripts - Arquivos Temporários e Antigos

## 📁 Conteúdo

Scripts antigos, de teste e debug que foram substituídos por versões finais.

## 🗑️ Categorias de Arquivos

### Scrapers Shopee (antigos)
- `scraper_shopee_*.py` - Múltiplas tentativas de scraping
  - `scraper_shopee_rapido.py`
  - `scraper_shopee_DEFINITIVO.py`
  - `scraper_shopee_FINAL.py`
  - `scraper_shopee_completo.py`
  - `scraper_shopee_busca.py`
  - `scraper_shopee_multistrategia.py`
  - etc.

**Problema**: Tentavam navegar pelas 92 páginas do site, mas a paginação não funcionava corretamente.

**Solução final**: `scripts/categorias/extrator_shopee_completo.py` (usa API REST)

### Scripts de Diagnóstico
- `diagnostico_*.py` - Scripts de debug
  - `diagnostico_shopee.py`
  - `diagnostico_paginacao.py`
  - `diagnostico_completo.py`
  - etc.

Usados para entender a estrutura da página antes de descobrir a API.

### Scripts de Teste
- `teste_*.py` - Testes diversos
  - `teste_login_emilar.py`
  - `teste_coletor.py`
  - etc.

## ✅ Scripts Oficiais

Os scripts **oficiais e funcionais** estão em:
```
scripts/categorias/
├── extrator_shopee_completo.py       (API Shopee - 1.459 categorias)
└── extrair_categorias_ml_api.py      (API ML - 12.223 categorias)

modulo02_motor_de_busca/
├── coletor_emilar_v1.py
├── coletor_clink_v2.py
└── coletor_zeinimport_v11.py
```

## 🗑️ Limpeza

Estes arquivos podem ser **deletados com segurança** após validação.

Para limpar:
```powershell
Remove-Item scripts\temp\* -Force
```

## 📝 Histórico

Estes scripts representam:
1. **Fase 1**: Tentativas de scraping via Playwright (não funcionou)
2. **Fase 2**: Busca por termos (parcial - 258 categorias)
3. **Fase 3**: Diagnósticos e debug
4. **Fase 4**: Descoberta da API oficial ✅

**Lição aprendida**: Sempre procurar por APIs oficiais antes de fazer scraping!
