@echo off
echo ===========================================
echo  COMMIT - Configuracao Streamlit Cloud
echo ===========================================
echo.

cd /d "%~dp0"

echo [1/3] Adicionando arquivos...
git add requirements.txt
git add .streamlit/config.toml
git add README_STREAMLIT.md

echo.
echo [2/3] Criando commit...
git commit -m "Configuracao Streamlit Cloud - Deploy Dashboard Online

Arquivos para deploy no Streamlit Cloud:
- requirements.txt: Dependencias para cloud (streamlit, plotly, pandas)
- .streamlit/config.toml: Configuracao de tema e servidor
- README_STREAMLIT.md: Guia completo de deploy

Instrucoes:
1. Criar conta em https://streamlit.io/cloud
2. Conectar com GitHub
3. New app -> Selecionar repositorio
4. Deploy automatico ao dar git push

URL esperada: https://radar-tonachina-USERNAME.streamlit.app"

echo.
echo [3/3] Status:
git log --oneline -1

echo.
echo ===========================================
echo  Para fazer deploy:
echo  1. git push origin main
echo  2. Acesse https://streamlit.io/cloud
echo  3. Conecte seu repositorio GitHub
echo  4. Deploy automatico!
echo ===========================================
pause
