# Guia de Obtenção de Credenciais API Shopee

## 📋 Resumo do Processo

**NÃO é necessário contato direto com a Shopee.** Todo o processo é feito online pelo portal oficial.

⏱️ **Tempo estimado:** 15-30 minutos  
💰 **Custo:** Gratuito  
🔗 **Portal:** https://open.shopee.com

---

## 🚀 Passo a Passo

### 1. Criar Conta no Shopee Open Platform

1. Acesse: https://open.shopee.com
2. Clique em **"Sign Up"** (Registrar)
3. Use a mesma conta/email da sua loja Shopee
4. Confirme o email de verificação

---

### 2. Registrar Aplicativo

1. Faça login no portal
2. Vá em **"My Apps"** → **"Create App"**
3. Preencha:
   - **App Name:** `Tonachina Arbitrage System` (ou nome desejado)
   - **App Type:** Selecione `Merchant` (Lojista)
   - **Description:** Sistema de análise de arbitragem de produtos
4. Clique **"Create"**

---

### 3. Obter Partner ID e Partner Key

Após criar o app, você verá:

```
Partner ID:    123456789  (número, salve em SHOPEE_PARTNER_ID)
Partner Key:   abc123...xyz789  (string longa, salve em SHOPEE_PARTNER_KEY)
```

⚠️ **IMPORTANTE:** O Partner Key é mostrado apenas UMA VEZ. Guarde com segurança!

---

### 4. Obter Shop ID

1. No portal, vá em **"Authorization"** → **"Shop Authorization"**
2. Clique **"Authorize Shop"**
3. Faça login com sua conta de vendedor Shopee
4. Autorize o aplicativo
5. O Shop ID será exibido (número, ex: `987654321`)

---

### 5. Configurar no Projeto

1. Copie o arquivo `.env.example` para `.env`:
   ```bash
   copy .env.example .env
   ```

2. Edite o arquivo `.env` e preencha:
   ```env
   SHOPEE_PARTNER_ID=123456789
   SHOPEE_PARTNER_KEY=abc123...xyz789
   SHOPEE_SHOP_ID=987654321
   ```

3. Valide a configuração:
   ```bash
   python -m modulo03_inteligencia_marketplace.adapters.marketplaces.validar_shopee
   ```

---

## 🔐 Permissões Necessárias

Ao autorizar, habilite estas permissões:

| Permissão | Descrição | Uso no Sistema |
|-------------|-----------|----------------|
| `item` | Gerenciar produtos | Buscar produtos e preços |
| `order` | Ver pedidos | Análise de vendas |
| `shop` | Info da loja | Identificação |

---

## 📚 Documentação Oficial

- **API Docs:** https://open.shopee.com/documents/v2
- **Autenticação:** https://open.shopee.com/documents/v2/openapi/authentication
- **Lista de Endpoints:** https://open.shopee.com/documents/v2/openapi/shop

---

## ⚠️ Observações Importantes

1. **Sandbox (Testes):** Use o ambiente de teste antes da produção
2. **Rate Limits:** Máximo 1000 requisições/minuto
3. **Token Renewal:** Tokens expiram em 4 horas (renovação automática necessária)
4. **CNPJ:** Recomendado ter CNPJ para taxas reduzidas

---

## 🆘 Suporte

Se encontrar problemas:

1. **Help Center:** https://open.shopee.com/help
2. **Developer Forum:** https://open.shopee.com/forum
3. **Email:** `openplatform@shopee.com`

---

## ✅ Checklist Pós-Configuração

- [ ] Conta criada no Open Platform
- [ ] Aplicativo registrado
- [ ] Partner ID anotado
- [ ] Partner Key guardado com segurança
- [ ] Shop ID obtido
- [ ] Arquivo `.env` configurado
- [ ] Validador executado com sucesso
