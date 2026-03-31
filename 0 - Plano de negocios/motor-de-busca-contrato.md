# Contrato do Motor de Busca

## Objetivo
Definir o formato exato entre a Fundação e o Motor de Busca para evitar retrabalho e quebra de integração.

## Entrada esperada
- dados do fornecedor
- URL inicial
- credenciais já validadas pela Fundação
- regras de API quando houver chamada externa
- caminhos seguros para logs e cache

## Saída esperada
- lista de produtos encontrados
- título
- SKU
- EAN
- marca
- preço
- imagem
- descrição curta
- URL de origem

## Regras do contrato
- tudo deve sair padronizado em um formato simples
- o módulo não deve decidir lucro ou margem
- o módulo não deve tomar decisão final de produto
- o módulo deve apenas coletar e organizar o que encontrou

## Dependência direta
- Fundação pronta e validada
- logs funcionando
- navegador preparado quando a coleta exigir Playwright

## Próximo passo
Depois deste contrato, o próximo documento será o desenho técnico do primeiro coletor.
