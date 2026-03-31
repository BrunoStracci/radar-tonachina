# TONACHINA - Radar de Oportunidades para Marketplaces

Sistema completo de coleta, análise e categorização de produtos para arbitragem em marketplaces (Shopee, Mercado Livre).

## 📁 Estrutura do Projeto

```
radar_tonachina/
│
├── 📁 0 - Plano de negocios/          # Documentação de negócio
│
├── 📁 modulo01_configuracoes/        # ⚙️ Configurações centralizadas
│   ├── senhas_e_acessos.py          # Credenciais
│   ├── taxas_e_limites_*.py         # Taxas Shopee/ML/Kwai
│   └── logger_do_sistema.py         # Sistema de logs
│
├── 📁 modulo02_motor_de_busca/       # 🔍 Coletores de fornecedores
│   ├── coletor_emilar_v1.py         # Coletor Emilar
│   ├── coletor_clink_v2.py          # Coletor Clink
│   └── coletor_zeinimport_v11.py    # Coletor Zeinimport
│
├── 📁 modulo03_inteligencia_marketplace/ # 🧠 Inteligência e ML
│   ├── core/                         # Schemas e entidades
│   │   └── produto_unificado.py     # Schema unificado
│   ├── config/                       # Configurações
│   │   ├── categorias_shopee.py     # Categorias Shopee
│   │   └── mapeamento_categorias.py # Mapeamento unificado
│   ├── services/                     # Serviços de negócio
│   │   ├── categorizador_ml.py      # Categorização automática
│   │   └── consolidador_fornecedores.py
│   └── scripts/                      # Scripts utilitários
│       └── gerar_embeddings_categorias.py
│
├── 📁 dados/                         # 💾 Dados do sistema
│   ├── categorias/                   # ✅ Categorias oficiais
│   │   ├── shopee_categorias_COMPLETO.csv (1.459 categorias)
│   │   ├── shopee_categorias_COMPLETO.json
│   │   └── ml_categorias_completo.json (12.223 categorias)
│   ├── logs/                         # Logs de execução
│   └── temp/                         # Arquivos temporários
│
├── 📁 scripts/                       # 🛠️ Scripts utilitários
│   ├── categorias/                   # Scripts de categorias
│   │   ├── extrator_shopee_completo.py (API oficial)
│   │   └── extrair_categorias_ml_api.py (API oficial)
│   └── temp/                         # Scripts antigos
│
├── 📁 docs/                          # 📚 Documentação técnica
├── 📁 docs_apis_e_politicas/        # 📋 Políticas de APIs
└── 📁 relatorios/                    # 📊 Relatórios gerados
```

## 🎯 Funcionalidades Principais

### 1. Coleta de Produtos
- **Emilar**: Coleta automática de produtos
- **Clink**: Coleta com cache SQLite
- **Zeinimport**: Coleta agendada

### 2. Categorização Automática
- **1.459 categorias Shopee** (via API oficial)
- **12.223 categorias Mercado Livre** (via API oficial)
- Categorização via Machine Learning (Sentence Transformers)
- Suporte a embeddings pré-computados

### 3. Inteligência de Marketplace
- Unificação de produtos de múltiplos fornecedores
- Cálculo de margens e taxas
- Identificação de oportunidades de arbitragem
- Schema flexível para dados heterogêneos

## 🚀 Início Rápido

### 1. Atualizar Categorias

**Shopee** (1.459 categorias):
```bash
python scripts/categorias/extrator_shopee_completo.py
```

**Mercado Livre** (12.223 categorias):
```bash
python scripts/categorias/extrair_categorias_ml_api.py
```

### 2. Executar Coletores

**Emilar**:
```bash
python modulo02_motor_de_busca/coletor_emilar_v1.py
```

**Clink**:
```bash
python modulo02_motor_de_busca/coletor_clink_v2.py
```

**Zeinimport**:
```bash
python modulo02_motor_de_busca/coletor_zeinimport_v11.py
```

### 3. Usar Categorização Automática

```python
from modulo03_inteligencia_marketplace.config.mapeamento_categorias import GerenciadorCategorias

# Carregar categorias
gerenciador = GerenciadorCategorias()

# Estatísticas
stats = gerenciador.estatisticas()
print(f"Shopee: {stats['shopee']['total']} categorias")
print(f"ML: {stats['mercado_livre']['total']} categorias")

# Buscar categoria
cat = gerenciador.buscar_categoria_shopee('100350')
print(cat['hierarquia'])  # "Roupas Femininas > Blusas > Regatas"
```

## 📊 Dados Disponíveis

### Categorias Shopee
- **Total**: 1.459 categorias
- **Categorias principais**: 27
- **Hierarquia**: Até 5 níveis
- **Arquivo**: `dados/categorias/shopee_categorias_COMPLETO.csv`

### Categorias Mercado Livre
- **Total**: 12.223 categorias
- **Estrutura**: Hierárquica com path_from_root
- **Arquivo**: `dados/categorias/ml_categorias_completo.json`

## 📚 Documentação

- **`ESTRUTURA_PROJETO.md`** - Estrutura detalhada e organização
- **`GUIA_COMPLETO_SISTEMA.md`** - Guia técnico completo
- **`modulo03_inteligencia_marketplace/INTEGRACAO_SHOPEE.md`** - Integração Shopee
- **`modulo03_inteligencia_marketplace/README_CATEGORIAS_SHOPEE.md`** - Uso de categorias

### READMEs por Pasta
- `dados/categorias/README.md` - Categorias oficiais
- `scripts/categorias/README.md` - Scripts de extração
- `dados/temp/README.md` - Arquivos temporários
- `scripts/temp/README.md` - Scripts antigos

## 🔧 Agendamento

### Configurar Coleta Automática

**Emilar**:
```powershell
.\agendador_coletor_emilar.ps1
```

**Clink**:
```powershell
.\agendador_coletor_clink.ps1
```

**Zeinimport**:
```powershell
.\agendador_coletor_zeinimport.ps1
```

## 🗂️ Organização

### Arquivos Principais
- ✅ Categorias oficiais em `dados/categorias/`
- ✅ Scripts oficiais em `scripts/categorias/`
- ✅ Coletores em `modulo02_motor_de_busca/`
- ✅ Inteligência em `modulo03_inteligencia_marketplace/`

### Arquivos Temporários
- 📁 `dados/temp/` - Arquivos antigos de categorias
- 📁 `scripts/temp/` - Scripts de teste/debug antigos

**Podem ser deletados após validação**

## 📈 Estatísticas

### Categorias Shopee
- Casa e Decoração: 164
- Esportes: 128
- Beleza: 122
- Mãe e Bebê: 113
- Moda Infantil: 99

### Integração
- ✅ Schema `ProdutoUnificado` suporta Shopee + ML
- ✅ Categorização automática via ML
- ✅ Mapeamento unificado de categorias
- ✅ Embeddings pré-computados (opcional)

---

**Última atualização**: 31/03/2026  
**Versão**: 2.0 - Organização completa + Integração Shopee
