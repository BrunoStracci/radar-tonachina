# 🚀 Guia para Subir Alterações para o GitHub

## ✅ Alterações Realizadas

### Organização do Projeto
- ✅ Criadas subpastas organizadas (`dados/categorias/`, `scripts/categorias/`, etc.)
- ✅ Movidos arquivos para locais corretos
- ✅ Criados READMEs em cada pasta

### Integração Shopee
- ✅ 1.459 categorias Shopee extraídas via API
- ✅ Integração completa no módulo 3
- ✅ Mapeamento unificado Shopee + Mercado Livre

### Documentação
- ✅ `ESTRUTURA_PROJETO.md` - Estrutura detalhada
- ✅ `INDICE_GERAL.md` - Índice navegacional
- ✅ `README.md` atualizado
- ✅ READMEs em cada pasta

### Novos Arquivos
```
modulo03_inteligencia_marketplace/
├── config/
│   ├── categorias_shopee.py
│   └── mapeamento_categorias.py
├── scripts/
│   └── gerar_embeddings_categorias.py
├── INTEGRACAO_SHOPEE.md
└── README_CATEGORIAS_SHOPEE.md

dados/
├── categorias/
│   ├── shopee_categorias_COMPLETO.csv
│   ├── shopee_categorias_COMPLETO.json
│   └── ml_categorias_completo.json
└── temp/ (arquivos antigos)

scripts/
├── categorias/
│   ├── extrator_shopee_completo.py
│   └── extrair_categorias_ml_api.py
└── temp/ (scripts antigos)

ESTRUTURA_PROJETO.md
INDICE_GERAL.md
```

---

## 📋 Opção 1: GitHub Desktop (Recomendado)

### Passo 1: Abrir GitHub Desktop
1. Abra o **GitHub Desktop**
2. Selecione o repositório `radar_tonachina`

### Passo 2: Revisar Alterações
Você verá todos os arquivos modificados/criados na aba "Changes"

### Passo 3: Fazer Commit
1. No campo de mensagem, digite:
   ```
   feat: Organização completa + Integração Shopee (1.459 categorias)
   
   - Estrutura organizada com subpastas (categorias/, temp/)
   - 1.459 categorias Shopee via API oficial
   - 12.223 categorias Mercado Livre
   - Integração completa no módulo 3
   - Mapeamento unificado Shopee + ML
   - Documentação completa (ESTRUTURA_PROJETO.md, INDICE_GERAL.md)
   - READMEs em cada pasta
   ```

2. Clique em **"Commit to main"** (ou branch atual)

### Passo 4: Push
1. Clique em **"Push origin"** no topo
2. Aguarde o upload completar

---

## 📋 Opção 2: Instalar Git e Usar Linha de Comando

### Passo 1: Instalar Git
1. Baixe: https://git-scm.com/download/win
2. Instale com configurações padrão
3. Reinicie o PowerShell

### Passo 2: Configurar Git (primeira vez)
```powershell
git config --global user.name "Seu Nome"
git config --global user.email "seu@email.com"
```

### Passo 3: Fazer Commit e Push
```powershell
cd C:\Users\bruno\CascadeProjects\radar_tonachina

# Adicionar todos os arquivos
git add .

# Commit
git commit -m "feat: Organização completa + Integração Shopee (1.459 categorias)

- Estrutura organizada com subpastas
- 1.459 categorias Shopee via API oficial
- Integração completa no módulo 3
- Documentação completa"

# Push
git push origin main
```

---

## 📋 Opção 3: Visual Studio Code

### Se você usa VS Code:
1. Abra a pasta do projeto no VS Code
2. Clique no ícone de **Source Control** (Ctrl+Shift+G)
3. Clique em **"+"** para adicionar todos os arquivos
4. Digite a mensagem de commit
5. Clique em **✓ Commit**
6. Clique em **"..."** → **Push**

---

## 📊 Resumo das Alterações

### Arquivos Novos (principais)
- `ESTRUTURA_PROJETO.md`
- `INDICE_GERAL.md`
- `dados/categorias/shopee_categorias_COMPLETO.csv`
- `dados/categorias/shopee_categorias_COMPLETO.json`
- `modulo03_inteligencia_marketplace/config/categorias_shopee.py`
- `modulo03_inteligencia_marketplace/config/mapeamento_categorias.py`
- `modulo03_inteligencia_marketplace/INTEGRACAO_SHOPEE.md`
- `scripts/categorias/extrator_shopee_completo.py`
- READMEs em múltiplas pastas

### Arquivos Modificados
- `README.md` (atualizado com nova estrutura)
- Arquivos movidos para subpastas organizadas

### Arquivos Movidos
- Categorias oficiais → `dados/categorias/`
- Scripts oficiais → `scripts/categorias/`
- Arquivos antigos → `dados/temp/` e `scripts/temp/`

---

## ✅ Checklist Antes do Push

- [ ] Revisar arquivos modificados
- [ ] Verificar se não há dados sensíveis (senhas, tokens)
- [ ] Confirmar que arquivos temporários estão em `/temp/`
- [ ] Testar que scripts principais funcionam
- [ ] Commit com mensagem descritiva
- [ ] Push para GitHub

---

## 🔒 Arquivos Ignorados (.gitignore)

Certifique-se que o `.gitignore` contém:
```
# Dados sensíveis
*.db
*.sqlite
cache/
logs/

# Temporários
temp/
*.tmp
*.log

# Python
__pycache__/
*.pyc
.env
```

---

**Qual opção você prefere usar?**
- GitHub Desktop (mais fácil)
- Git CLI (após instalar)
- VS Code (se já usa)
