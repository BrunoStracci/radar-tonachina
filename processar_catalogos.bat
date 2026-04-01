@echo off
echo ============================================
echo  PROCESSAR CATÁLOGOS DA PASTA DOWNLOADS
echo ============================================
echo.

cd /d "%~dp0"

echo [1/2] Verificando dependências...
python -c "import pdfplumber" 2>nul || python -m pip install pdfplumber -q
python -c "import PyPDF2" 2>nul || python -m pip install PyPDF2 -q
python -c "import pandas" 2>nul || python -m pip install pandas -q

echo.
echo [2/2] Processando PDFs...
python processar_catalogos_downloads.py

echo.
pause
