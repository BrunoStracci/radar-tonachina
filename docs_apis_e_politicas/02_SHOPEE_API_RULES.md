# 📚 SHOPEE OPEN PLATFORM: Guia de Integração (2026)

## 1. Engenharia de Segurança (HMAC-SHA256)
A Shopee possui a API mais restrita em termos de criptografia.
* Todas as requisições exigem uma assinatura digital (`sign`).
* A assinatura é gerada concatenando: `Partner_ID + API_Path + Timestamp + Access_Token + Shop_ID`.
* O resultado deve ser criptografado usando o algoritmo **HMAC-SHA256** com a `Partner_Key`.
* O robô precisará de um módulo dedicado apenas para gerar essa assinatura em microssegundos antes de cada disparo.

## 2. Estrutura de Autorização
Diferente do ML, a Shopee exige que o dono da loja clique em um link gerado pelo nosso robô para autorizar o acesso (O authorization link). O robô precisará gerar esse link na fase de setup.

## 3. Gestão de Produtos (Upload)
* A Shopee exige o mapeamento de Atributos Obrigatórios dependendo da categoria.
* Limites de mídia: Imagens devem ter proporção 1:1, tamanho máximo de 2MB.
