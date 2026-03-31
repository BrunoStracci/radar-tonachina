@echo off
chcp 65001 >nul
echo ================================================
echo CONFIGURAR AGENDAMENTO CLINK - TONACHINA
echo ================================================
echo.
echo Este script criara uma tarefa agendada no Windows
echo para executar o coletor Clink automaticamente
echo todos os dias as 05:00 da manha.
echo.
echo AVISO: Execute este script COMO ADMINISTRADOR
echo (Botao direito - Executar como administrador)
echo.
pause

echo.
echo Criando tarefa agendada...
echo.

schtasks /create /tn "Coletor Clink Diario" /tr "powershell.exe -ExecutionPolicy Bypass -File 'c:\Users\zoe\OneDrive\Área de Trabalho\TONACHINA\DESENVOLVIMENTO APP - TONACHINA\agendador_coletor_clink.ps1'" /sc daily /st 05:00 /rl HIGHEST /f

if %ERRORLEVEL% neq 0 (
    echo.
    echo ================================================
    echo ERRO: Nao foi possivel criar a tarefa.
    echo ================================================
    echo.
    echo Possiveis causas:
    echo 1. Voce nao executou como administrador
    echo 2. Permissoes insuficientes no Windows
    echo.
    echo Solucao manual:
    echo 1. Abra o Agendador de Tarefas (taskschd.msc)
    echo 2. Crie uma nova tarefa basica
    echo 3. Nome: Coletor Clink Diario
    echo 4. Disparador: Diariamente as 05:00
    echo 5. Acao: Iniciar programa
    echo 6. Programa: powershell.exe
    echo 7. Argumentos: -ExecutionPolicy Bypass -File "c:\Users\zoe\OneDrive\Área de Trabalho\TONACHINA\DESENVOLVIMENTO APP - TONACHINA\agendador_coletor_clink.ps1"
    echo.
    pause
    exit /b 1
)

echo.
echo ================================================
echo TAREFA CRIADA COM SUCESSO!
echo ================================================
echo.
echo O coletor Clink sera executado automaticamente
echo todos os dias as 05:00 da manha.
echo.
echo Logs serao salvos em: dados\logs\
echo.
echo Para verificar:
echo - Abra o Agendador de Tarefas (taskschd.msc)
echo - Procure por "Coletor Clink Diario"
echo.
pause
