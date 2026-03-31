# 📑 Índice Geral do Projeto - Radar Tonachina

## 🎯 Navegação Rápida

### Documentação Principal
- [README.md](README.md) - Visão geral e início rápido
- [ESTRUTURA_PROJETO.md](ESTRUTURA_PROJETO.md) - Estrutura detalhada
- [GUIA_COMPLETO_SISTEMA.md](GUIA_COMPLETO_SISTEMA.md) - Guia técnico completo
- [GUIA_RAPIDO_CONSOLIDACAO.md](GUIA_RAPIDO_CONSOLIDACAO.md) - Guia rápido

### Documentação Específica
- [docs/categorias_shopee.md](docs/categorias_shopee.md) - Categorias Shopee
- [docs/categorias_mercado_livre.md](docs/categorias_mercado_livre.md) - Categorias ML
- [docs/resumo_categorias_plataformas.md](docs/resumo_categorias_plataformas.md) - Resumo geral
- [relatorio_extracao_shopee.md](relatorio_extracao_shopee.md) - Relatório de extração

---

## 📁 Por Módulo

### Módulo 1 - Configurações
**Pasta**: `modulo01_configuracoes/`

Configurações centralizadas do sistema:
- `senhas_e_acessos.py` - Credenciais de APIs
- `taxas_e_limites_shopee_2026.py` - Taxas Shopee
- `taxas_e_limites_mercado_livre_2026.py` - Taxas ML
- `taxas_e_limites_kwai_2026.py` - Taxas Kwai
- `logger_do_sistema.py` - Sistema de logs

### Módulo 2 - Motor de Busca
**Pasta**: `modulo02_motor_de_busca/`

Coletores de produtos:
- `coletor_emilar_v1.py` - **Coletor Emilar** (principal)
- `coletor_clink_v2.py` - **Coletor Clink** (com cache)
- `coletor_zeinimport_v11.py` - **Coletor Zeinimport** (agendado)

**Como usar**:
```bash
python modulo02_motor_de_busca/coletor_emilar_v1.py
```

### Módulo 3 - Inteligência Marketplace
**Pasta**: `modulo03_inteligencia_marketplace/`

Sistema de categorização e análise:

#### Core
- `core/produto_unificado.py` - Schema unificado de produtos
- `core/entidades.py` - Entidades do domínio
- `core/classificadores.py` - Classificadores

#### Config
- `config/categorias_shopee.py` - Referência Shopee
- `config/mapeamento_categorias.py` - **Mapeamento unificado** ⭐
- `config/settings.py` - Configurações

#### Services
- `services/categorizador_ml.py` - **Categorização automática** ⭐
- `services/consolidador_fornecedores.py` - Consolidação
- `services/pipeline_consolidacao.py` - Pipeline

#### Scripts
- `scripts/gerar_embeddings_categorias.py` - Gera embeddings ML

**Documentação**:
- [INTEGRACAO_SHOPEE.md](modulo03_inteligencia_marketplace/INTEGRACAO_SHOPEE.md)
- [README_CATEGORIAS_SHOPEE.md](modulo03_inteligencia_marketplace/README_CATEGORIAS_SHOPEE.md)

---

## 💾 Dados

### Categorias Oficiais
**Pasta**: `dados/categorias/`

Arquivos principais (usar estes):
- `shopee_categorias_COMPLETO.csv` - **1.459 categorias Shopee**
- `shopee_categorias_COMPLETO.json` - Formato JSON
- `ml_categorias_completo.json` - **12.223 categorias ML**
- `mercado_livre_categorias_completo.json` - Versão alternativa

**README**: [dados/categorias/README.md](dados/categorias/README.md)

### Arquivos Temporários
**Pasta**: `dados/temp/`

Arquivos antigos/debug (podem ser deletados):
- Versões antigas de categorias Shopee
- Arquivos de diagnóstico
- HTMLs de debug

**README**: [dados/temp/README.md](dados/temp/README.md)

### Logs
**Pasta**: `dados/logs/`

Logs de execução dos coletores

---

## 🛠️ Scripts

### Scripts de Categorias
**Pasta**: `scripts/categorias/`

Scripts oficiais para atualizar categorias:
- `extrator_shopee_completo.py` - **Extrator Shopee via API** ⭐
- `extrair_categorias_ml_api.py` - **Extrator ML via API** ⭐

**Como usar**:
```bash
python scripts/categorias/extrator_shopee_completo.py
python scripts/categorias/extrair_categorias_ml_api.py
```

**README**: [scripts/categorias/README.md](scripts/categorias/README.md)

### Scripts Temporários
**Pasta**: `scripts/temp/`

Scripts antigos de teste/debug (podem ser deletados):
- Múltiplas versões de scrapers
- Scripts de diagnóstico
- Scripts de teste

**README**: [scripts/temp/README.md](scripts/temp/README.md)

### Scripts Utilitários (raiz)
Scripts diversos na raiz do projeto:
- `organizar_dados.py` - Organização de dados
- `verificar_calculos.py` - Validação de cálculos
- `teste_taxas_shopee.py` - Teste de taxas

---

## 🔧 Agendadores

Scripts PowerShell para agendamento automático:
- `agendador_coletor_emilar.ps1` - Agenda Emilar
- `agendador_coletor_clink.ps1` - Agenda Clink
- `agendador_coletor_zeinimport.ps1` - Agenda Zeinimport

**Executar**:
```powershell
.\agendador_coletor_emilar.ps1
```

---

## 📚 Documentação por Tópico

### Categorias
1. [Categorias Shopee](docs/categorias_shopee.md) - 1.459 categorias
2. [Categorias ML](docs/categorias_mercado_livre.md) - 12.223 categorias
3. [Resumo Geral](docs/resumo_categorias_plataformas.md)
4. [Integração Shopee](modulo03_inteligencia_marketplace/INTEGRACAO_SHOPEE.md)

### APIs
1. [Políticas ML](docs_apis_e_politicas/01_MERCADO_LIVRE_API_RULES.md)
2. [Credenciais Shopee](docs/API_SHOPEE_CREDENCIAIS.md)

### Coletores
1. [Guia Completo](GUIA_COMPLETO_SISTEMA.md)
2. [Guia Rápido](GUIA_RAPIDO_CONSOLIDACAO.md)

---

## 🎯 Fluxos Principais

### 1. Atualizar Categorias
```bash
# Shopee
python scripts/categorias/extrator_shopee_completo.py

# Mercado Livre
python scripts/categorias/extrair_categorias_ml_api.py
```

### 2. Coletar Produtos
```bash
# Emilar
python modulo02_motor_de_busca/coletor_emilar_v1.py

# Clink
python modulo02_motor_de_busca/coletor_clink_v2.py

# Zeinimport
python modulo02_motor_de_busca/coletor_zeinimport_v11.py
```

### 3. Categorizar Produtos
```python
from modulo03_inteligencia_marketplace.config.mapeamento_categorias import GerenciadorCategorias

gerenciador = GerenciadorCategorias()
categorias_shopee = gerenciador.obter_categorias_shopee_para_embedding()
```

---

## 📊 Estatísticas do Projeto

### Categorias
- **Shopee**: 1.459 categorias (27 principais)
- **Mercado Livre**: 12.223 categorias

### Fornecedores
- **Emilar**: Coletor principal
- **Clink**: Com sistema de cache
- **Zeinimport**: Com agendamento

### Módulos
- **3 módulos** principais
- **100+ scripts** utilitários
- **Documentação completa** em cada pasta

---

## 🗑️ Limpeza

### Arquivos que podem ser deletados
```powershell
# Temporários de dados
Remove-Item dados\temp\* -Force

# Temporários de scripts
Remove-Item scripts\temp\* -Force
```

### Arquivos que devem ser mantidos
- ✅ `dados/categorias/*` - Categorias oficiais
- ✅ `scripts/categorias/*` - Scripts oficiais
- ✅ `modulo0*/*` - Todos os módulos
- ✅ Documentação (*.md)

---

**Última atualização**: 31/03/2026  
**Organização**: Completa com subpastas e READMEs
