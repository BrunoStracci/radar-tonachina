# 🚀 Guia de Início Rápido

## ⚡ Começar em 5 Minutos

### 1. Instalar Dependências (2 min)

```bash
pip install rapidfuzz requests python-dotenv pandas
```

### 2. Verificar Cache Clink (1 min)

```bash
# Se cache não existe, execute:
python modulo02_motor_de_busca/coletor_clink_v2.py
```

### 3. Executar Análise (2 min)

```bash
python modulo03_inteligencia_marketplace/main_arbitragem.py --limite 50
```

**Pronto!** Relatório gerado em `relatorios/oportunidades_YYYY-MM-DD.csv`

---

## 📋 Checklist Pré-Execução

- [ ] Python 3.12+ instalado
- [ ] Dependências instaladas (`pip install -r requirements_arbitragem.txt`)
- [ ] Cache Clink populado (executar `coletor_clink_v2.py`)
- [ ] Arquivo `.env` configurado (copiar de `.env.example`)

---

## 🎯 Comandos Úteis

### Verificar Status
```bash
python modulo03_inteligencia_marketplace/main_arbitragem.py --status
```

### Análise Rápida (50 produtos)
```bash
python modulo03_inteligencia_marketplace/main_arbitragem.py --limite 50
```

### Análise Completa
```bash
python modulo03_inteligencia_marketplace/main_arbitragem.py
```

### Margem Customizada (18%)
```bash
python modulo03_inteligencia_marketplace/main_arbitragem.py --margem-minima 0.18
```

### Modo Debug
```bash
python modulo03_inteligencia_marketplace/main_arbitragem.py --debug --limite 10
```

---

## 📊 Entendendo o Relatório CSV

| Coluna | Descrição |
|--------|-----------|
| **Código** | SKU do fornecedor |
| **Título** | Nome do produto |
| **Custo (R$)** | Preço de compra no fornecedor |
| **Preço Sugerido (R$)** | Preço otimizado para venda |
| **Margem Líquida (%)** | Lucro após todas as taxas |
| **Classificação** | Estrela/Base/Ruptura/Oceano Azul |
| **ROI (%)** | Retorno sobre investimento |
| **Lucro Unitário (R$)** | Lucro por unidade vendida |

---

## 🔧 Solução de Problemas

### Erro: "Cache Clink não encontrado"

**Solução:**
```bash
python modulo02_motor_de_busca/coletor_clink_v2.py
```

### Erro: "ModuleNotFoundError: No module named 'rapidfuzz'"

**Solução:**
```bash
pip install rapidfuzz
```

### Erro: "Credenciais Shopee não configuradas"

**Solução:**
1. Copie `.env.example` para `.env`
2. Preencha as credenciais Shopee
3. Ou execute sem API Shopee (modo simulação)

---

## 📈 Próximos Passos

### Fase 1 ✅ (Concluído)
- [x] MVP funcional
- [x] Análise de margem
- [x] Classificadores
- [x] Relatórios CSV

### Fase 2 🚧 (Em Desenvolvimento)
- [ ] Integração real com API Shopee
- [ ] Busca automática no marketplace
- [ ] Repricing dinâmico
- [ ] Dashboard Streamlit

### Fase 3 📅 (Planejado)
- [ ] CLIP (pareamento visual)
- [ ] Machine Learning preditivo
- [ ] Análise de sentimento
- [ ] Webhooks e alertas

---

## 💡 Dicas

1. **Comece pequeno**: Use `--limite 50` nas primeiras execuções
2. **Ajuste margem**: Teste diferentes valores de `--margem-minima`
3. **Revise classificações**: Nem toda "Oportunidade" é viável
4. **Valide manualmente**: Sempre confira os top 10 antes de investir

---

## 📞 Suporte

- **README completo**: `modulo03_inteligencia_marketplace/README.md`
- **Plano detalhado**: `.windsurf/plans/plano-implementacao-completo-api-shopee-f449cc.md`
- **Teste do sistema**: `python modulo03_inteligencia_marketplace/teste_mvp.py`
