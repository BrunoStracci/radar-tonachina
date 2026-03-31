# 🚀 Deploy no Streamlit Cloud

Guia passo a passo para publicar o dashboard online (acessível de qualquer lugar).

## 📋 Pré-requisitos

1. Conta no [GitHub](https://github.com) (gratuita)
2. Conta no [Streamlit Cloud](https://streamlit.io/cloud) (gratuita)
3. Repositório GitHub público com este código

## 🔗 Passos para Deploy

### 1. Criar Repositório GitHub

```bash
# No seu computador, na pasta do projeto
cd c:\Users\bruno\CascadeProjects\radar_tonachina

# Inicializar git (se ainda não fez)
git init

# Adicionar todos os arquivos
git add .

# Commit
git commit -m "Configuracao para Streamlit Cloud"

# Criar repositório no GitHub (via web interface)
# Depois conectar e fazer push:
git remote add origin https://github.com/SEU-USUARIO/radar-tonachina.git
git branch -M main
git push -u origin main
```

### 2. Conectar ao Streamlit Cloud

1. Acesse: https://streamlit.io/cloud
2. Clique em "Sign in" → "Continue with GitHub"
3. Autorize o Streamlit Cloud a acessar seus repositórios
4. Clique em "New app"
5. Selecione:
   - **Repository**: `SEU-USUARIO/radar-tonachina`
   - **Branch**: `main`
   - **Main file path**: `modulo03_inteligencia_marketplace/dashboard_streamlit.py`
6. Clique em "Deploy"

### 3. Configurar Variáveis de Ambiente (Opcional)

Se sua API estiver em outro lugar (não localhost), configure:

No Streamlit Cloud:
1. Vá em "Settings" (⚙️) no seu app
2. Clique em "Secrets"
3. Adicione:
```toml
API_BASE_URL = "https://sua-api.com"
```

## 🌐 Acesso

Após o deploy, seu dashboard estará disponível em:

**`https://radar-tonachina-SEU-USUARIO.streamlit.app`**

Ou um nome personalizado que você escolher.

## 🔄 Atualizações

Quando fizer alterações no código:

```bash
git add .
git commit -m "Atualizacao dashboard"
git push origin main
```

O Streamlit Cloud **redeploy automaticamente**!

## ⚠️ Importante

### API Localhost

Se sua API FastAPI está rodando localmente (`localhost:8000`), o Streamlit Cloud **não conseguirá acessá-la**.

Opções:
1. **Deploy da API também** ( Railway, Render, Heroku)
2. **Usar mock data** no dashboard para demo
3. **VPN/Rede privada** (avançado)

### Para Demo/Teste

O dashboard mostrará dados de exemplo se a API não responder.

## 📞 Suporte

- Documentação Streamlit: https://docs.streamlit.io
- Comunidade: https://discuss.streamlit.io
- GitHub Streamlit: https://github.com/streamlit/streamlit

## ✨ Funcionalidades no Cloud

✅ Interface web responsiva  
✅ Acesso de qualquer dispositivo  
✅ Atualizações automáticas (git push)  
✅ SSL/HTTPS incluso  
✅ 1GB de storage (plano gratuito)  

## 🎨 Personalizar

Para mudar tema/cores, edite `.streamlit/config.toml`:

```toml
[theme]
primaryColor = "#FF4B4B"
backgroundColor = "#0E1117"
secondaryBackgroundColor = "#262730"
textColor = "#FAFAFA"
```

---

**Pronto! Seu dashboard online em 5 minutos!** 🎉
