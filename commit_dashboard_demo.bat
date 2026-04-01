@echo off
echo ===========================================
echo  COMMIT - Dashboard Demo (Streamlit Cloud)
echo ===========================================
echo.

cd /d "%~dp0"

echo [1/3] Adicionando arquivo...
git add modulo03_inteligencia_marketplace/dashboard_demo.py

echo.
echo [2/3] Criando commit...
git commit -m "Dashboard Demo - Versao com dados de demonstracao para Streamlit Cloud

Implementacao:
- dashboard_demo.py: Dashboard standalone com dados mockados
- dashboard_demo.py: Funciona sem API backend (localhost:8000)
- dashboard_demo.py: 5 paginas completas (Dashboard, Produtos, Oportunidades, Alertas, Analise)
- dashboard_demo.py: Dados simulados realistas (10 produtos, 4 oportunidades, 3 alertas)
- dashboard_demo.py: Graficos Plotly interativos
- dashboard_demo.py: Filtros e busca funcionais
- dashboard_demo.py: Banner 'MODO DEMONSTRACAO' visivel

Dados incluidos:
- Produtos de 3 fornecedores (Emilar, Clink, Zeinimport)
- Categorias automaticas com scores
- Oportunidades de arbitragem com margens 17-37%
- Alertas de pricing (alta/media prioridade)
- Analise de precos de mercado simulada

Como usar no Streamlit Cloud:
1. Acesse https://streamlit.io/cloud
2. New app -> Selecione este repositorio
3. Main file path: modulo03_inteligencia_marketplace/dashboard_demo.py
4. Deploy!

URL: https://radar-tonachina-USERNAME.streamlit.app"

echo.
echo [3/3] Status:
git log --oneline -1

echo.
echo ===========================================
echo  Dashboard Demo criado!
echo  Para deploy no Streamlit Cloud:
echo    Main file path: modulo03_inteligencia_marketplace/dashboard_demo.py
echo ===========================================
pause
