# Fundação do Sistema

## Objetivo
Criar a base técnica que sustenta todo o projeto sem misturar regra de negócio com configuração.

## Estrutura sugerida

```text
DESENVOLVIMENTO APP - TONACHINA/
├── 0 - Plano de negocios/
│   ├── leia-me-plano-de-negocios.md
│   └── fundacao-base.md
├── modulo01_configuracoes/
│   ├── __init__.py
│   ├── senhas_e_acessos.py
│   ├── politicas_de_apis_2026.py
│   ├── logger_do_sistema.py
│   └── iniciador_do_navegador.py
├── modulo02_motor_de_busca/
│   ├── __init__.py
│   ├── buscador_mercado_livre.py
│   ├── buscador_tendencias.py
│   └── extrator_avantpro.py
├── modulo03_traducao_match/
├── modulo04_cerebro/
├── modulo05_executor/
├── modulo06_integracoes/
├── dados/
├── logs/
└── testes/
```

## Função de cada parte

- **0 - Plano de negocios**
  - guarda as decisões do projeto
  - registra novas ideias antes de virar código

- **modulo01_configuracoes**
  - concentra credenciais
  - políticas de API
  - logs
  - inicialização do navegador

- **modulo02_motor_de_busca**
  - será o primeiro motor funcional
  - coleta e busca dados

- **modulo03_traducao_match**
  - compara produtos de forma inteligente
  - cruza nomes, EAN, marca e imagem

- **modulo04_cerebro**
  - calcula margem
  - monta score
  - decide o que vale a pena

- **modulo05_executor**
  - envia ações para ERP e marketplaces

- **modulo06_integracoes**
  - centraliza APIs, webhooks e autenticação

- **dados**
  - arquivos de entrada, saída e apoio

- **logs**
  - registros rotativos do sistema

- **testes**
  - validações automáticas e testes de segurança

## Regra da Fundação

- não misturar regra de negócio com configuração
- não espalhar lógica crítica em arquivos grandes
- não depender de caminhos fixos
- manter tudo simples de localizar
- criar uma única porta de entrada para a base

## Peça prática já prevista

- `modulo01_configuracoes/fundacao.py`
  - entrada central da Fundação
  - reúne configurações, políticas, logs e navegador
  - facilita imports futuros sem espalhar referências pelo projeto

## Próximo passo

Depois da Fundação, o próximo bloco natural é o **Motor de Busca**.
