# Bloco 2: Motor de Busca (Coletor Clink)

## Data de entrada no projeto
26 de março de 2026

## O que é este bloco
Primeiro coletor funcional do sistema. Responsável por buscar dados no site do fornecedor Clink Import e transformar em estrutura padronizada para os próximos módulos.

## Por que entrou agora
- A Fundação (módulo 1) já está validada e operacional
- O usuário definiu que quer começar pela coleta de dados do Clink
- É o fluxo natural: Fundação → Coleta → Tradução → Cérebro → Executor

## Tecnologias escolhidas
- **Playwright assíncrono**: páginas dinâmicas com JavaScript
- **Dataclasses**: estrutura de saída tipada e padronizada
- **Integração com Fundação**: usa Senhas e log do módulo 1

## Arquivos criados
- `modulo02_motor_de_busca/coletor_clink.py` - coletor principal
- `modulo01_configuracoes/senhas_e_acessos.py` - atualizado com credenciais Clink
- `0 - Plano de negocios/coletor-clink-desenho.md` - documentação técnica

## Regras de negócio do coletor
- NÃO decide se produto vale a pena (isso é do Cérebro)
- NÃO calcula margem (isso é do Cérebro)
- APENAS coleta e organiza dados brutos
- Entrega estrutura padronizada para próximo módulo

## Campos que o coletor extrai
| Campo | Tipo | Descrição |
|-------|------|-----------|
| titulo | str | Nome completo do produto |
| codigo | str | Código SKU (ex: CK4527) |
| url | str | Link do produto no site |
| preco_unitario | float | Preço avulso (após login) |
| valor_caixa | float | Preço da caixa (após login) |
| qtd_caixa_master | int | Quantidade na caixa master |
| especificacoes | dict | Ficha técnica (material, dimensões, etc) |
| informacoes | str | Descrição completa |
| imagem_url | str | URL da imagem principal |

## Próximo bloco na fila
**Tradução e Match**: receberá os dados do coletor e começará a cruzar informações com marketplaces.

## Status
✅ Desenhado  
✅ Implementado  
⏳ Aguardando teste com credenciais reais
