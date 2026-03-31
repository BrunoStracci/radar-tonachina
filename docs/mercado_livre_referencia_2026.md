# Mercado Livre — Referência Completa para Vendedores 2026

> Conteúdo equivalente ao hub `vendedores.mercadolivre.com.br/aprender`.
> Obtido via pesquisa sistemática: hub oficial + gosmarter, koncili, joompulse, arcosscale (mar/2026).
> **Arquivo de código correspondente:** `modulo01_configuracoes/taxas_e_limites_mercado_livre_2026.py`

---

## 1. ESTRUTURA DE TAXAS E COMISSÕES

### 1.1 Tipos de anúncio

| Tipo | Comissão | Parcelamento comprador | Visibilidade |
|------|----------|------------------------|--------------|
| Grátis | 0% | Não | Baixa; máx 10 anúncios, 1 unidade, 60 dias |
| Clássico | **10% a 14%** (por categoria) | Não | Padrão |
| Premium | **15% a 19%** (por categoria) | Até 12× sem juros | Alta |

**Valores representativos usados no código:** Clássico 13%, Premium 17%.  
Para subcategorias específicas, consulte o Simulador de Custos oficial.

### 1.2 Custo fixo por unidade vendida (produtos abaixo de R$ 79)

| Faixa de preço | Custo fixo | Observação |
|---------------|------------|------------|
| Abaixo de R$ 12,50 | 50% do valor do produto | Regra proporcional |
| R$ 12,50 a R$ 29,00 | R$ 6,25 | — |
| R$ 29,01 a R$ 50,00 | R$ 6,50 | — |
| R$ 50,01 a R$ 78,99 | R$ 6,75 | — |
| R$ 79,00 ou mais | **R$ 0,00** | Sem custo fixo |

**Livros (custo fixo reduzido):**

| Faixa | Custo fixo |
|-------|------------|
| < R$ 6,00 | 50% do valor |
| R$ 6,00 a R$ 29,00 | R$ 3,00 |
| R$ 29,01 a R$ 50,00 | R$ 3,50 |
| R$ 50,01 a R$ 79,00 | R$ 4,00 |

**Supermercado:** custo fixo de R$ 1 a R$ 6 para produtos até R$ 199 (faixas específicas).

### 1.3 Mudanças de março/2026 (vigência 02/03/2026)

- Reajuste nas tabelas de frete (Mercado Envios / Flex)
- Full: **+7,6%** na armazenagem diária; **+5%** na retirada de estoque; **+5–10%** na coleta
- Produtos < R$79 no Full: custo fixo por unidade → **custo variável** (peso + dimensões + preço)
- **Multa R$ 9/unidade** por divergência de inventário ≥ 100% entre real e declarado
- **+6,4%** na armazenagem para itens parados > 6 meses

### 1.4 Comissões por categoria (referência)

| Grande categoria | Clássico | Premium |
|-----------------|----------|---------|
| Eletrônicos | ~13% | ~17% |
| Informática | ~12–13% | ~16–17% |
| Moda e Vestuário | ~14% | ~18–19% |
| Beleza e Cosméticos | ~14% | ~18% |
| Casa e Decoração | ~12–13% | ~16–17% |
| Esportes e Fitness | ~13% | ~17% |
| Brinquedos | ~13% | ~17% |
| Livros | ~10% | ~15% |
| Supermercado | taxas especiais | taxas especiais |

> ⚠️ Percentuais exatos variam por subcategoria. Sempre validar no Seller Center antes de precificar.

---

## 2. FÓRMULA DE CÁLCULO DE CUSTO REAL

```
Custo total do pedido = CP + EMB + IMP + CF + ENV + FULL + ADS + (P × COM)
Lucro líquido        = P − Custo total
Margem líquida (%)   = Lucro líquido ÷ P

onde:
  CP   = custo do produto
  EMB  = embalagem + manuseio
  IMP  = impostos (Simples Nacional ~5%)
  CF   = custo fixo por unidade (quando P < R$79)
  ENV  = custo de envio / subsídio frete grátis
  FULL = armazenagem diária (se usar Full)
  ADS  = Mercado Ads (custo médio por venda)
  COM  = comissão % da categoria
```

**Exemplo real (Eletrônicos Clássico, P = R$ 199,90):**
- Custo produto: R$ 110,00 | Embalagem: R$ 3,50 | Impostos: R$ 8,00
- Custo fixo: R$ 0 (P > R$79) | Frete (líquido): R$ 14,00 | Full: R$ 0 | Ads: R$ 10,00
- Comissão 13%: R$ 25,99
- **Custo total: R$ 171,49 → Margem: 14,2%**

---

## 3. FRETE E LOGÍSTICA

### 3.1 Modalidades

| Modalidade | Descrição |
|-----------|-----------|
| Mercado Envios (ME) | Envio padrão com etiqueta ML; coleta ou entrega em agência |
| Mercado Envios Flex | Entrega no mesmo dia ou dia seguinte; vendedor gerencia |
| Mercado Envios Full | Fulfillment: estoque no CD do ML; ML cuida de tudo |

### 3.2 Frete Grátis

- Em produtos ≥ R$ 79, o ML incentiva frete grátis com subsídio parcial
- Custo real depende: peso, dimensões, distância, reputação do vendedor
- **MercadoLíderes** têm desconto adicional no custo do frete subsidiado
- Se frete real > limite, comprador pode pagar a diferença (frete grátis vira desconto parcial)

### 3.3 Mercado Envios Full — custos de armazenagem (pós-mar/2026)

| Peso do item | Custo aproximado/unidade/dia |
|-------------|------------------------------|
| Até 500g | ~R$ 0,012 |
| 500g a 2kg | ~R$ 0,022 |
| 2kg a 5kg | ~R$ 0,075 |
| Acima de 5kg | ~R$ 0,170 |

**Multas Full:**
- Itens parados > 6 meses: +6,4% no custo de armazenagem
- Divergência de inventário ≥ 100%: R$ 9,00/unidade
- Excesso de espaço: taxa diária por unidade excedente

**Quando Full vale a pena:** produto com giro alto (< 30 dias), ticket que suporta logística, ganho de conversão reduz necessidade de Ads.

---

## 4. PAGAMENTOS E PRAZOS

| Situação | Prazo para receber |
|---------|-------------------|
| MercadoLíder (qualquer envio) | **11 dias** após confirmação de entrega |
| Vendedor comum + comprador confirma | **5 dias** |
| Vendedor comum sem confirmação | **28 dias** após aprovação do pagamento |

- Transferência para conta bancária: sem custo
- Antecipação disponível via Mercado Pago (taxas variáveis)

---

## 5. REPUTAÇÃO (TERMÔMETRO)

### 5.1 Cores e critérios

| Cor | Impacto |
|-----|---------|
| 🟢 Verde Escuro | Máxima visibilidade; acesso a MercadoLíder |
| 🟢 Verde Claro | Boa visibilidade, mas sem status ML |
| 🟡 Amarelo | Alcance reduzido; clientes desconfiados |
| 🟠 Laranja | Quase sem vendas orgânicas |
| 🔴 Vermelho | Anúncios praticamente invisíveis |

### 5.2 Limites para manter reputação VERDE

| Métrica | Limite |
|---------|--------|
| Reclamações | ≤ 3% das vendas |
| Cancelamentos | ≤ 2,5% das vendas |
| Atrasos de envio | ≤ 3% das vendas |

- Avaliação: **últimos 3 meses** OU **últimas 60 vendas** (o que ocorrer primeiro)
- Ativa após a **5ª entrega** concluída
- Um único critério acima do limite já rebaixa a cor imediatamente

---

## 6. MERCADOLÍDER

### 6.1 Requisitos base (todos obrigatórios)

| Requisito | Limite |
|-----------|--------|
| Reputação | Verde Escuro |
| Tempo de cadastro | ≥ 4 meses |
| Reclamações | < 1% das vendas |
| Reclamações mediadas pelo ML | < 0,5% |
| Cancelamentos | < 0,5% |
| Despachos atrasados | < 6% |

### 6.2 Níveis e metas (últimos 3 meses)

| Nível | Vendas mínimas | Faturamento mínimo |
|-------|---------------|-------------------|
| MercadoLíder (base) | Volume significativo | — |
| **MercadoLíder Gold** | ≥ 575 vendas | ≥ R$ 118.400 |
| **MercadoLíder Platinum** | ≥ 1.725 vendas | ≥ R$ 296.000 |

### 6.3 Benefícios MercadoLíder

- Prioridade e visibilidade superior nos anúncios
- Desconto no custo do frete grátis
- Prazo de recebimento reduzido (11 dias)
- Atendimento prioritário e reuniões de capacitação

---

## 7. MERCADO ADS

### 7.1 Tipos de anúncios

| Tipo | Cobrança | Destino | Quem pode usar |
|------|----------|---------|----------------|
| Product Ads | CPC | Resultados de busca + páginas de concorrentes | Todos |
| Display Ads | CPM (banners) | Diversas áreas do site/app | Todos |
| Brand Ads | CPC institucional | Topo dos resultados com logo + produtos | Lojas Oficiais |
| Retargeting | CPC | Usuários que visitaram sem comprar | Todos |

### 7.2 KPIs essenciais

| KPI | Fórmula | Meta |
|-----|---------|------|
| CTR | Cliques ÷ Impressões | Quanto maior, melhor |
| CPC | Investimento ÷ Cliques | Monitorar vs. margem |
| ACOS | Investimento Ads ÷ Receita Ads | **ACOS < Margem Bruta** |
| TACOS | Investimento Ads ÷ Receita Total | Indicador estratégico |

**Regra de ouro:** se ACOS > margem bruta, você está vendendo no prejuízo via Ads.

**Distribuição de orçamento sugerida (70-20-10):**
- 70% em Product Ads (conversão direta)
- 20% em Display / Brand (awareness)
- 10% em testes e novos formatos

---

## 8. MINHA PÁGINA (ex-Mercado Shops)

- A partir de 2026, o Mercado Shops foi substituído pela **Minha Página**
- Custo: **R$ 99/mês**
- Vantagem: não aplica o custo fixo de R$ 6,25–6,75 por unidade
- Tarifas reduzidas com intermediação do Mercado Pago (1,99% a 11,99%)

---

## 9. PROGRAMA REMESSA CONFORME

- Vigência: 2025 em diante
- Para vendedores de **dropshipping ou importação**
- Impostos de importação calculados e pagos pelo **comprador** no momento da compra
- Elimina surpresas e atrasos na alfândega

---

## 10. ANÚNCIO GRÁTIS — LIMITAÇÕES

- 0% de comissão
- Duração: 60 dias
- Máximo: 10 anúncios simultâneos, 1 unidade por anúncio
- Baixa exposição nos resultados de busca
- Limite de uso: 20 vendas/ano (usados) ou 5 vendas/ano (novos)
- Não disponível para MercadoLíder e usuários Profissional do Mercado Pago

---

## 11. SEO E ANÚNCIOS DE QUALIDADE

**Estrutura de título recomendada:**
```
Marca + Nome/Modelo + Principal Característica + Palavra-chave de busca
```

**Imagens:**
- Mínimo: 500×500px
- Ideal: 2000×2000px, formato 1:1, fundo branco na imagem principal
- Incluir: imagens contextuais, detalhes e infográficos

**Ficha técnica:** preencher completamente — reduz reclamações por divergência de produto.

**Avaliações:** ferramenta "Moedas por Avaliação" incentiva reviews com foto/vídeo.
