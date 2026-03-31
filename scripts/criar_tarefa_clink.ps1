# Script PowerShell para criar tarefa agendada do Coletor Clink
# Execute este script como Administrador (botão direito → Executar como administrador)

$action = New-ScheduledTaskAction -Execute "powershell.exe" -Argument "-ExecutionPolicy Bypass -File `"c:\Users\zoe\OneDrive\Área de Trabalho\TONACHINA\DESENVOLVIMENTO APP - TONACHINA\agendador_coletor_clink.ps1`""

$trigger = New-ScheduledTaskTrigger -Daily -At "05:00"

$settings = New-ScheduledTaskSettingsSet -RunOnlyIfNetworkAvailable -StartWhenAvailable

$principal = New-ScheduledTaskPrincipal -UserId "$env:USERNAME" -LogonType Interactive -RunLevel Highest

Register-ScheduledTask -TaskName "Coletor Clink Diario" -Action $action -Trigger $trigger -Settings $settings -Principal $principal -Description "Executa coleta automatica do Clink todos os dias as 05:00"

Write-Host "`n========================================" -ForegroundColor Green
Write-Host "TAREFA CRIADA COM SUCESSO!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Green
Write-Host "`nDetalhes:"
Write-Host "- Nome: Coletor Clink Diario"
Write-Host "- Horario: 05:00 todos os dias"
Write-Host "- Script: agendador_coletor_clink.ps1"
Write-Host "- Logs: dados\logs\"
Write-Host "`nPara verificar:"
Write-Host "- Abra o Agendador de Tarefas (taskschd.msc)"
Write-Host "- Procure por 'Coletor Clink Diario'"
Write-Host "========================================"
