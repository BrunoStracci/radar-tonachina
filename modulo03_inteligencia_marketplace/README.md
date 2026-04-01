# 🎯 Sistema de Arbitragem Tática Multimodal

[![Module 3 CI/CD](https://github.com/brunostacci/radar-tonachina/actions/workflows/module03-ci-cd.yml/badge.svg)](https://github.com/brunostacci/radar-tonachina/actions/workflows/module03-ci-cd.yml)

Sistema profissional de inteligência de mercado para identificar oportunidades de arbitragem entre fornecedores e marketplaces.

## 📋 Funcionalidades

### ✅ Implementado (MVP - FASE 1)

- **Estrutura Hexagonal**: Arquitetura modular anti-erosão
- **Integração Clink**: Adapter para coletor existente
- **API Shopee**: Cliente completo com autenticação HMAC-SHA256
- **Pareamento Textual**: RapidFuzz com múltiplas métricas
- **Calculadora de Margem**: Considera todas as taxas (Shopee, ML, impostos)
- **Classificadores**: Estrela, Base, Ruptura, Oceano Azul
- **CLI Completo**: Interface de linha de comando
- **Relatórios CSV**: Exportação estruturada

### 🚧 Em Desenvolvimento (FASE 2)

- Pareamento Visual (CLIP)
- Repricing Engine (ajuste automático de preços)
- Automation Hub (criação automática de anúncios)
- Dashboard Streamlit

### 📅 Planejado (FASE 3)

- Machine Learning Preditivo
- Análise de Sentimento (NLP)
- Webhooks e Alertas
- Integração Mercado Livre

## 🚀 Instalação

### 1. Instalar Dependências

```bash
pip install -r requirements_arbitragem.txt
```

### 2. Configurar Credenciais

Copie `.env.example` para `.env` e preencha:

```bash
# Shopee Open Platform
SHOPEE_PARTNER_ID=seu_partner_id
SHOPEE_PARTNER_KEY=sua_partner_key
SHOPEE_SHOP_ID=seu_shop_id

# Clink Import
CLINK_USER=seu_usuario
CLINK_PASS=sua_senha
```

### 3. Coletar Dados do Fornecedor

Execute o coletor Clink primeiro para popular o cache:

```bash
python modulo02_motor_de_busca/coletor_clink_v2.py
```

## 📖 Uso

### Verificar Status

```bash
python modulo03_inteligencia_marketplace/main_arbitragem.py --status
```

### Análise Básica

```bash
python modulo03_inteligencia_marketplace/main_arbitragem.py
```

### Análise com Parâmetros Customizados

```bash
# Margem mínima de 18%
python modulo03_inteligencia_marketplace/main_arbitragem.py --margem-minima 0.18

# Limitar a 50 produtos
python modulo03_inteligencia_marketplace/main_arbitragem.py --limite 50

# Modo debug
python modulo03_inteligencia_marketplace/main_arbitragem.py --debug
```

### Exportar para Arquivo Específico

```bash
python modulo03_inteligencia_marketplace/main_arbitragem.py --output meu_relatorio.csv
```

## 📁 Estrutura do Projeto

```
modulo03_inteligencia_marketplace/
├── core/                          # Domínio (regras de negócio)
│   ├── entidades.py              # ProdutoFornecedor, ProdutoMarketplace, Oportunidade
│   ├── calculadora_margem.py     # Cálculos de margem e ROI
│   └── classificadores.py        # Estrela, Base, Ruptura, Oceano Azul
│
├── adapters/                      # Infraestrutura
│   ├── api_clients/
│   │   └── shopee_api.py         # Cliente API Shopee
│   └── fornecedores/
│       └── adapter_clink.py      # Integração com Clink
│
├── services/                      # Casos de uso
│   └── pareador_produtos.py      # Matching fornecedor ↔ marketplace
│
├── config/
│   └── settings.py               # Configurações centralizadas
│
└── main_arbitragem.py            # CLI principal
```

## 🔧 Arquitetura

### Hexagonal (Ports & Adapters)

```
┌─────────────────────────────────────────┐
│           CORE (Domínio)                │
│  - Entidades                            │
│  - Regras de Negócio                    │
│  - Classificadores                      │
└─────────────────────────────────────────┘
              ↕
┌─────────────────────────────────────────┐
│         SERVICES (Aplicação)            │
│  - Pareamento                           │
│  - Análise de Giro                      │
│  - Geração de Relatórios                │
└─────────────────────────────────────────┘
              ↕
┌─────────────────────────────────────────┐
│       ADAPTERS (Infraestrutura)         │
│  - API Shopee                           │
│  - Adapter Clink                        │
│  - Persistência                         │
└─────────────────────────────────────────┘
```

## 💰 Cálculo de Margem

### Taxas Consideradas

**Shopee:**
- Comissão: 12%
- Taxa de pagamento: 2%
- Taxa de serviço: 1%

**Impostos:**
- Simples Nacional: 6%

**Custos Operacionais:**
- Embalagem: R$ 2,50/unidade

### Fórmula

```
Margem Líquida = (Preço Venda - Taxas - Custos - Custo Produto) / Preço Venda
```

## 🏷️ Classificações

### Estrela ⭐
- Idade: 30-60 dias
- IT (Índice de Tração): > 5 vendas/dia
- **Ação**: Entrar rápido, alto potencial

### Base 🏗️
- Idade: > 120 dias
- IT: 2-5 vendas/dia
- Margem: > 15%
- **Ação**: Sustentação, vendas constantes

### Ruptura 🔥
- Estoque zerado
- Histórico: > 100 vendas
- **Ação**: Oportunidade imediata

### Oceano Azul 🌊
- Concorrência: < 3 vendedores
- Poucas avaliações
- **Ação**: Explorar nicho

## 📊 Exemplo de Saída

```
🎯 SISTEMA DE ARBITRAGEM TÁTICA MULTIMODAL
======================================================================
📦 Fornecedor: CLINK
🛒 Marketplace: SHOPEE
💰 Margem mínima: 12.0%
======================================================================

📥 [1/5] Carregando produtos do fornecedor...
✅ 1247 produtos carregados do fornecedor

🔌 [2/5] Conectando ao marketplace...
✅ Conectado à loja: TonaChinaShop

🔍 [3/5] Analisando oportunidades...
✅ 342 oportunidades encontradas

🏷️  [4/5] Classificando oportunidades...
   Estrela: 23
   Base: 87
   Ruptura: 12
   Oceano Azul: 15
   Oportunidade: 205

📄 [5/5] Gerando relatório...
✅ Relatório salvo: relatorios/oportunidades_2026-03-30.csv

======================================================================
📊 RESUMO DA ANÁLISE
======================================================================
Produtos analisados: 1247
Oportunidades encontradas: 342
Margem média: 18.3%
ROI médio: 45.2%
Investimento total necessário: R$ 45.230,00
Lucro potencial total: R$ 20.450,00
```

## 🔑 API Shopee

### Como Obter Acesso

1. Acesse: https://open.shopee.com/
2. Faça login com sua conta de vendedor
3. Clique em "Get Access" ou "Developer Console"
4. Crie uma aplicação:
   - Nome: "TonaChinaArbitrage"
   - Tipo: "Merchant Application"
   - Permissões: Product (R/W), Order (R), Shop (R)
5. Aguarde aprovação (3-7 dias)
6. Copie credenciais para `.env`

### Endpoints Utilizados

- `GET /api/v2/product/get_item_list` - Lista produtos
- `GET /api/v2/product/get_item_base_info` - Detalhes de produtos
- `POST /api/v2/product/update_price` - Atualiza preço
- `POST /api/v2/product/add_item` - Cria produto

## 🐛 Troubleshooting

### "Cache Clink não encontrado"

Execute o coletor Clink primeiro:
```bash
python modulo02_motor_de_busca/coletor_clink_v2.py
```

### "Credenciais Shopee não configuradas"

Verifique se `.env` contém:
- `SHOPEE_PARTNER_ID`
- `SHOPEE_PARTNER_KEY`
- `SHOPEE_SHOP_ID`

### "Falha ao conectar com Shopee API"

1. Verifique se credenciais estão corretas
2. Confirme que aplicação foi aprovada
3. Teste conexão: `python main_arbitragem.py --status`

## 📚 Próximos Passos

1. **Solicitar acesso à API Shopee** (se ainda não tiver)
2. **Executar análise inicial**: `python main_arbitragem.py --limite 50`
3. **Revisar oportunidades** no CSV gerado
4. **Ajustar parâmetros** conforme necessário
5. **Implementar FASE 2** (Repricing + Automation)

## 🤝 Contribuindo

Este é um sistema interno. Para modificações:

1. Mantenha arquitetura hexagonal
2. Adicione testes para novas funcionalidades
3. Documente mudanças neste README
4. Use comentários em português no código

## 📄 Licença

Uso interno - TonaChinaShop © 2026
