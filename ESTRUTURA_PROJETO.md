# Radar Tonachina - Estrutura do Projeto

## 📁 Estrutura de Pastas

```
radar_tonachina/
├── 0 - Plano de negocios/          # Documentação de negócio
├── dados/                           # Dados extraídos e processados
│   ├── categorias/                  # ✅ NOVO - Categorias organizadas
│   ├── logs/                        # Logs do sistema
│   └── temp/                        # ✅ NOVO - Arquivos temporários
├── docs/                            # Documentação técnica
├── docs_apis_e_politicas/          # Políticas e regras de APIs
├── modulo01_configuracoes/         # Configurações do sistema
├── modulo02_motor_de_busca/        # Coletores de fornecedores
├── modulo03_inteligencia_marketplace/ # Inteligência e categorização
├── relatorios/                      # Relatórios gerados
└── scripts/                         # Scripts utilitários
    ├── categorias/                  # ✅ NOVO - Scripts de categorias
    ├── coletores/                   # ✅ NOVO - Scripts de coleta
    └── utilitarios/                 # ✅ NOVO - Scripts diversos
```

## 📊 Dados

### Categorias Finais (usar estes)
- **Shopee**: `dados/categorias/shopee_categorias_COMPLETO.csv` (1.459 categorias)
- **Shopee JSON**: `dados/categorias/shopee_categorias_COMPLETO.json`
- **Mercado Livre**: `dados/categorias/ml_categorias_completo.json` (12.223 categorias)

### Arquivos Temporários
Movidos para `dados/temp/` - podem ser deletados após validação

## 🔧 Scripts

### Categorias
- `scripts/categorias/extrator_shopee_completo.py` - **USAR ESTE** (extrai via API)
- `scripts/categorias/extrator_categorias_ml_api.py` - Extrator ML via API

### Coletores
- `modulo02_motor_de_busca/coletor_emilar_v1.py`
- `modulo02_motor_de_busca/coletor_clink_v2.py`
- `modulo02_motor_de_busca/coletor_zeinimport_v11.py`

### Agendadores
- `agendador_coletor_emilar.ps1`
- `agendador_coletor_clink.ps1`
- `agendador_coletor_zeinimport.ps1`

## 🚀 Módulos

### Módulo 1 - Configurações
Configurações centralizadas, credenciais, taxas e limites de APIs

### Módulo 2 - Motor de Busca
Coletores de produtos de fornecedores (Emilar, Clink, Zeinimport)

### Módulo 3 - Inteligência Marketplace
- Categorização automática (ML)
- Unificação de produtos
- Cálculo de margens
- Arbitragem de preços

## 📝 Documentação

### Principal
- `README.md` - Visão geral
- `GUIA_COMPLETO_SISTEMA.md` - Guia técnico completo
- `GUIA_RAPIDO_CONSOLIDACAO.md` - Guia rápido

### Específica
- `docs/categorias_shopee.md` - Categorias Shopee
- `docs/categorias_mercado_livre.md` - Categorias ML
- `modulo03_inteligencia_marketplace/INTEGRACAO_SHOPEE.md` - Integração Shopee

## 🗑️ Limpeza Recomendada

### Arquivos para Mover para `dados/temp/`
```
shopee_categorias.csv (antigo)
shopee_categorias_busca.csv (teste)
shopee_categorias_exploracao.csv (teste)
shopee_categorias_final.csv (incompleto)
shopee_categorias_guia_completo.csv (antigo)
shopee_categorias_UNICAS.csv (teste)
shopee_*.html (debug)
shopee_*.json (parciais/debug)
diagnostico_*.json (debug)
```

### Scripts para Mover para `scripts/temp/`
```
scraper_shopee_*.py (múltiplas versões antigas)
diagnostico_*.py (debug)
extrair_categorias_*.py (versões antigas)
teste_*.py (testes)
```

## ✅ Arquivos Principais a Manter

### Dados
- `dados/categorias/shopee_categorias_COMPLETO.csv`
- `dados/categorias/shopee_categorias_COMPLETO.json`
- `dados/categorias/ml_categorias_completo.json`

### Scripts
- `scripts/categorias/extrator_shopee_completo.py`
- `scripts/categorias/extrator_categorias_ml_api.py`
- `modulo02_motor_de_busca/coletor_*.py`

### Configuração
- `modulo01_configuracoes/*.py`
- `modulo03_inteligencia_marketplace/config/*.py`

## 🔄 Próximos Passos

1. ✅ Criar subpastas organizadas
2. ⏳ Mover arquivos antigos para temp/
3. ⏳ Atualizar READMEs em cada pasta
4. ⏳ Validar que tudo funciona
5. ⏳ Deletar arquivos temp/ após validação
