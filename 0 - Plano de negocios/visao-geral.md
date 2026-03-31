# Plano de Negócios - Visão Geral

**Projeto:** Tonachina 2026  
**Data de início:** Março 2026  
**Regra:** Toda nova ideia entra aqui antes de virar código

---

## Blocos do Projeto (em ordem)

### ✅ Bloco 1: Fundação
- **Status:** Concluído
- **Arquivos:** `modulo01_configuracoes/`
- **Função:** Base técnica que sustenta todo o sistema
- **Contém:** Credenciais, políticas, logs, navegador

**Documentação:**
- `fundacao-base.md` - estrutura e regras

---

### ✅ Bloco 2: Motor de Busca (Coletor Clink)
- **Status:** Implementado, aguardando teste
- **Arquivos:** `modulo02_motor_de_busca/coletor_clink.py`
- **Função:** Coletar dados do fornecedor Clink Import
- **Contém:** Login, navegação, extração de produtos

**Documentação:**
- `bloco-02-motor-de-busca.md` - visão geral do bloco
- `coletor-clink-desenho.md` - detalhes técnicos

---

### ⏳ Bloco 3: Tradução e Match
- **Status:** Planejado
- **Função:** Cruzar dados do Clink com marketplaces
- **Entrada:** Produtos do coletor
- **Saída:** Matches encontrados (SKU, EAN, título similar)

---

### ⏳ Bloco 4: Cérebro
- **Status:** Planejado
- **Função:** Calcular margem, score e decidir se vale a pena
- **Entrada:** Produtos com matches
- **Saída:** Lista priorizada de oportunidades

---

### ⏳ Bloco 5: Executor
- **Status:** Planejado
- **Função:** Criar/atualizar anúncios em Tiny, Olist, marketplaces
- **Entrada:** Produtos aprovados pelo Cérebro
- **Saída:** Anúncios publicados

---

### ⏳ Bloco 6: Integrações e Controle
- **Status:** Planejado
- **Função:** APIs, webhooks, rate limits, cache, filas
- **Contém:** Proteção contra bloqueios e escala

---

## Como usar este plano

1. **Nova ideia apareceu?** → Registra aqui primeiro
2. **Decidir prioridade** → Agora, depois ou nunca
3. **Aprovar estrutura** → Só então virar código

## Arquivos desta pasta

| Arquivo | O que contém |
|---------|--------------|
| `leia-me-plano-de-negocios.md` | Apontador para o plano principal |
| `fundacao-base.md` | Desenho da Fundação (Bloco 1) |
| `bloco-02-motor-de-busca.md` | Visão geral do Motor de Busca |
| `coletor-clink-desenho.md` | Detalhes técnicos do coletor |
| `motor-de-busca-base.md` | Conceitos do Motor de Busca |
| `motor-de-busca-contrato.md` | Contrato de entrada/saída |
| `visao-geral.md` | Este arquivo - mapa completo |

---

**Próxima decisão:** Validar coletor Clink com teste real ou seguir para Bloco 3 (Tradução/Match)?
