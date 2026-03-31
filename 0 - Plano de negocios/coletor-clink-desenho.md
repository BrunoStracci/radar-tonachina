# Coletor Clink - Desenho Técnico

## O que foi entregue
Arquivo: `modulo02_motor_de_busca/coletor_clink.py`

## Tecnologia escolhida
- **Playwright assíncrono**: páginas dinâmicas, requer login
- **Dataclasses**: estrutura de saída padronizada
- **Fundação integrada**: usa Senhas e log do módulo 1

## Fluxo do coletor
1. Login automático com credenciais
2. Navegação por categorias
3. Coleta de URLs de produtos
4. Extração individual de cada produto
5. Saída estruturada em `ProdutoClink`

## Campos extraídos
- Título
- Código (SKU)
- URL
- Preço unitário
- Valor por caixa
- Quantidade na caixa master
- Especificações (ficha técnica)
- Informações/descricoes
- URL da imagem

## Padrões de saída
```python
ProdutoClink(
    titulo=str,
    codigo=str,
    url=str,
    preco_unitario=Optional[float],
    valor_caixa=Optional[float],
    qtd_caixa_master=Optional[int],
    especificacoes=dict,
    informacoes=str,
    imagem_url=Optional[str]
)
```

## Integração com Fundação
- Importa `Senhas` para credenciais
- Importa `log` para rastreabilidade
- Usa caminhos relativos (não hardcoded)

## Validação e ajustes realizados
- ✅ Adicionadas credenciais `CLINK_USER` e `CLINK_PASS` na classe `Senhas`
- ✅ Corrigido factory para usar atributos de classe (não método `.get()`)
- ✅ Estrutura validada e pronta para testes

## Notas importantes
- Os seletores CSS (`.preco-unitario`, `.caixa-master`, etc.) são placeholders
- Precisarão de ajuste fino quando o usuário testar com login real
- A paginação nas categorias pode precisar de rolagem ou navegação adicional

## Como testar
1. Adicionar no `.env`:
   ```
   CLINK_USER=seu_email
   CLINK_PASS=sua_senha
   ```
2. Executar: `python modulo02_motor_de_busca/coletor_clink.py`
3. Verificar seletores no navegador (F12 → Inspecionar elemento)

## Próximo passo
Validar coleta real com credenciais ou seguir para próximo módulo (tradução/match).
