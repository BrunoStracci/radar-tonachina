@echo off
chcp 65001 >nul
echo ========================================
echo COLETOR CLINK - EXECUCAO AUTOMATICA
echo ========================================
echo Data/Hora: %date% %time%
echo ========================================
echo.
powershell.exe -ExecutionPolicy Bypass -File "c:\Users\zoe\OneDrive\Área de Trabalho\TONACHINA\DESENVOLVIMENTO APP - TONACHINA\agendador_coletor_clink.ps1" %*
if %ERRORLEVEL% neq 0 (
    echo.
    echo ERRO na execucao. Codigo: %ERRORLEVEL%
    pause
    exit /b %ERRORLEVEL%
)
echo.
echo Execucao concluida.
