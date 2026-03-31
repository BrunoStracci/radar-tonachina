# 📚 MERCADO LIVRE: Guia de Integração e Políticas (2026)

## 1. Regras de Autenticação (OAuth 2.0)
O Mercado Livre **não usa tokens fixos**. A segurança é baseada no fluxo OAuth 2.0.
* **App ID & Secret Key:** Identificadores únicos do aplicativo criados no painel de desenvolvedor.
* **Access Token:** Chave de acesso temporária. **Expira a cada 6 horas**.
* **Refresh Token:** Usado para gerar um novo Access Token sem intervenção humana. O nosso robô DEVE ter um "CRON Job" rodando a cada 5 horas para renovar o token automaticamente.

## 2. Políticas de Cadastramento (Evitando Suspensões)
Conforme a política oficial (ajuda/politicas-para-cadastramento-de-produtos_1002):
* **Infração de Propriedade Intelectual (PPPI):** É estritamente proibido usar logotipos oficiais (ex: "Nike", "Apple") em produtos paralelos. O robô deve possuir uma *Blacklist* de palavras-chave.
* **Imagens:** A primeira foto deve ter fundo **100% branco**, sem marcas d'água, sem bordas e sem texto. O robô deve validar isso.
* **Categorização:** Anunciar na categoria errada intencionalmente para pagar menos comissão gera banimento sumário do anúncio.

## 3. Webhooks (Notificações)
* **Proibido fazer Polling:** Não faça requisições de hora em hora perguntando por novas vendas (`/orders/search`).
* O nosso servidor deve expor uma rota segura (ex: `POST /webhooks/ml`). O ML enviará um "ping" contendo apenas o `ID` do pedido ou da pergunta. O robô então usa esse `ID` para buscar os detalhes completos na API.
