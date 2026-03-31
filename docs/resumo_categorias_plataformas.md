# Resumo Comparativo - Categorias das Plataformas

> Data: 2026-03-30

## 📊 Estatísticas

| Plataforma | Categorias Principais | Subcategorias | Níveis | Total |
|------------|----------------------|---------------|--------|-------|
| **Mercado Livre** | 32 | ~12,191 | 7 | **12,223** |
| **Shopee** | 31 | 140 | 2 | **171** |
| **Emilar** | 32 | - | 1 | **32** |

---

## 🏆 Top Categorias por Plataforma

### Mercado Livre (Top 10)
1. Brinquedos e Hobbies (52 subcategorias)
2. Acessórios para Veículos (47)
3. Calçados, Roupas e Bolsas (44)
4. Agro (37)
5. Bebês (30)
6. Beleza e Cuidado Pessoal (26)
7. Casa, Móveis e Decoração (24)
8. Carros, Motos e Outros (20)
9. Celulares e Telefones (20)
10. Câmeras e Acessórios (22)

### Shopee (Top 10)
1. Roupas Femininas (14 subcategorias)
2. Casa e Construção (7)
3. Esportes e Lazer (7)
4. Sapatos Femininos (6)
5. Roupas Masculinas (6)
6. Acessórios para Veículos (6)
7. Alimentos e Bebidas (5)
8. Bolsas Femininas (5)
9. Sapatos Masculinos (5)
10. Eletrodomésticos (5)

---

## 📁 Arquivos Gerados

### Mercado Livre
- `dados/ml_categorias_completo.json` (25MB)
- `dados/ml_categorias_hierarquia.md`
- `dados/ml_categorias_lista_completa.txt`

### Shopee
- `dados/shopee_categorias_completo.json`
- `dados/shopee_categorias_completo.md`
- `dados/shopee_categorias_lista.txt`

### Emilar
- `dados/categorias_shopee.md` (referência)
- `docs/categorias_mercado_livre.md` (referência)

---

## 🎯 Mapeamento Útil: Produtos Emilar → Categorias

| Categoria Emilar | Mercado Livre | Shopee |
|-----------------|---------------|--------|
| Utilidades Domésticas | Casa, Móveis e Decoração > Cozinha | Casa e Construção |
| Ferramentas | Ferramentas > Ferramentas Manuais | Casa e Construção > Ferramentas |
| Pet | Animais | Animais Domésticos |
| Beleza/Perfumaria | Beleza e Cuidado Pessoal > Perfumes | Beleza |
| Papelaria | Arte, Papelaria e Armarinho | Papelaria |
| Brinquedos | Brinquedos e Hobbies | Brinquedos e Hobbies |
| Eletrodomésticos | Eletrodomésticos | Eletrodomésticos |
| Informática/PC | Informática | Computadores e Acessórios |

---

## 📈 Próximos Passos Sugeridos

1. **Mapeamento Detalhado**: Criar tabela completa de correspondência Emilar → ML/Shopee
2. **Regras de Negócio**: Definir regras automáticas de categorização por palavras-chave
3. **Validação**: Testar categorização com produtos reais
4. **Atualização**: Scripts para manter categorias atualizadas
