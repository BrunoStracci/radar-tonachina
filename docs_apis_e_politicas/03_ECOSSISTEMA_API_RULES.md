# 📚 ECOSSISTEMA: Tiny ERP, Kwai Shop e Olist

## 1. Tiny ERP (Banco Central)
* **Ponto Crítico:** Rate limit de **2 requisições por segundo**.
* **Estratégia do Robô:** Todo envio de estoque ou busca de produtos deve ser enfileirado. Não podemos usar disparo paralelo (multithreading agressivo) contra a API do Tiny.

## 2. Kwai Shop
* **A Regra de Ouro:** Focado em Social Commerce. A API exige o preenchimento da `affiliate_commission_rate` (percentual destinado aos criadores de conteúdo). Se enviado vazio, o produto falha na distribuição orgânica.

## 3. Olist
* **Mapeamento (De/Para):** A API do Olist é altamente restritiva com variações (SKU). O robô deve garantir que um produto com Variação de Cor (ex: "Vermelho") seja enviado como um produto "Pai" e a variação como "Filho" na árvore de categorias do Olist.
