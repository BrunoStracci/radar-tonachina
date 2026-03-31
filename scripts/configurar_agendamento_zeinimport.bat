@echo off
chcp 65001 >nul
echo ========================================
echo CONFIGURACAO DE AGENDAMENTO - ZEINIMPORT
echo ========================================
echo.
echo Criando tarefa agendada para 04:00 AM diariamente...
echo.

:: Remove tarefa existente se houver
schtasks /Delete /TN "Coletor Zeinimport Diario" /F 2>nul

:: Cria nova tarefa para executar às 04:00 todos os dias
schtasks /Create ^
    /TN "Coletor Zeinimport Diario" ^
    /TR "\"%~dp0executar_coletor_zeinimport.bat\"" ^
    /SC DAILY ^
    /ST 04:00 ^
    /RL HIGHEST ^
    /RU SYSTEM ^
    /F

if %ERRORLEVEL% equ 0 (
    echo.
    echo ========================================
    echo TAREFA AGENDADA COM SUCESSO!
    echo ========================================
    echo.
    echo Horario: 04:00 AM todos os dias
    echo Nome: Coletor Zeinimport Diario
    echo.
    echo Para verificar: schtasks /Query /TN "Coletor Zeinimport Diario"
    echo Para executar manualmente: schtasks /Run /TN "Coletor Zeinimport Diario"
    echo.
    pause
) else (
    echo.
    echo ========================================
    echo ERRO: Nao foi possivel criar a tarefa.
    echo ========================================
    echo.
    echo Possiveis causas:
    echo - Permissao de administrador necessaria
    echo - Windows Task Scheduler desabilitado
    echo.
    echo Tente executar este script como Administrador.
    echo.
    pause
    exit /b 1
)
