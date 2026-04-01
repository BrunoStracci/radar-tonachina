@echo off
echo ============================================
echo  BAIXAR CATÁLOGOS DO GOOGLE DRIVE
echo ============================================
echo.

cd /d "%~dp0"

echo [1/3] Instalando ferramenta de download...
python -m pip install gdown -q

echo.
echo [2/3] Criando pastas...
if not exist "dados\fornecedores_novos" mkdir "dados\fornecedores_novos"

echo.
echo [3/3] Baixando arquivos...
echo.
echo 📁 Clear Tech...
gdown --folder "https://drive.google.com/drive/folders/11i0_-kb-DcBREMo1p9KQfQUZ23YbMs2J" -O "dados\fornecedores_novos\clear_tech" --quiet

echo 📁 Flexgold...
gdown --folder "https://drive.google.com/drive/folders/1VCoX33rh_QGktmnvE6CKoqcdSuMBJUka" -O "dados\fornecedores_novos\flexgold" --quiet

echo 📁 Onyxtrade...
gdown --folder "https://drive.google.com/drive/folders/1RJtt3QHzUN30VbYvQg_nhTr2RQuvD1iY" -O "dados\fornecedores_novos\onyxtrade" --quiet

echo.
echo ============================================
echo  ✅ DOWNLOAD CONCLUÍDO!
echo ============================================
echo.
echo Arquivos salvos em: dados\fornecedores_novos\
echo.
echo Próximo passo:
echo   python processar_catalogos_pdf.py
echo.
pause
