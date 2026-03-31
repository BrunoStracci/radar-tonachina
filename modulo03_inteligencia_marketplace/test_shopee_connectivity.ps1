# Script PowerShell para testar conectividade com Shopee
# Execução: .\test_shopee_connectivity.ps1

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "🔍 TESTE DE CONECTIVIDADE - SHOPEE API" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host ""

$endpoints = @(
    @{Name="Shopee Open Platform"; URL="https://open.shopee.com"},
    @{Name="Partner API"; URL="https://partner.shopeemobile.com"},
    @{Name="Sandbox Test"; URL="https://account.sandbox.test-stable.shopee.com"},
    @{Name="Shopee Brasil"; URL="https://shopee.com.br"},
    @{Name="Login Shopee"; URL="https://shopee.com.br/buyer/login"}
)

$results = @()

foreach ($endpoint in $endpoints) {
    Write-Host "Testando: $($endpoint.Name)" -ForegroundColor Yellow
    Write-Host "URL: $($endpoint.URL)" -ForegroundColor Gray
    
    try {
        $response = Invoke-WebRequest -Uri $endpoint.URL -TimeoutSec 10 -UseBasicParsing -ErrorAction Stop
        
        $status = $response.StatusCode
        
        if ($status -eq 200) {
            Write-Host "✅ Status: $status - OK" -ForegroundColor Green
            $results += @{Name=$endpoint.Name; Status="OK"; Code=$status}
        } else {
            Write-Host "⚠️  Status: $status" -ForegroundColor Yellow
            $results += @{Name=$endpoint.Name; Status="OTHER"; Code=$status}
        }
        
    } catch {
        $errorMsg = $_.Exception.Message
        
        if ($errorMsg -match "403") {
            Write-Host "⚠️  Status: 403 - Forbidden (pode precisar autenticação)" -ForegroundColor Yellow
            $results += @{Name=$endpoint.Name; Status="FORBIDDEN"; Code=403}
        }
        elseif ($errorMsg -match "404") {
            Write-Host "⚠️  Status: 404 - Not Found" -ForegroundColor Yellow
            $results += @{Name=$endpoint.Name; Status="NOT_FOUND"; Code=404}
        }
        elseif ($errorMsg -match "timeout") {
            Write-Host "❌ ERRO: Timeout (> 10s)" -ForegroundColor Red
            $results += @{Name=$endpoint.Name; Status="TIMEOUT"; Code=$null}
        }
        else {
            Write-Host "❌ ERRO: $($errorMsg.Substring(0, [Math]::Min(100, $errorMsg.Length)))" -ForegroundColor Red
            $results += @{Name=$endpoint.Name; Status="ERROR"; Code=$null}
        }
    }
    
    Write-Host "------------------------------------------------------------" -ForegroundColor Gray
    Write-Host ""
}

# Resumo
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "📊 RESUMO DOS TESTES" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host ""

$successCount = ($results | Where-Object { $_.Status -eq "OK" }).Count
$totalCount = $results.Count

foreach ($result in $results) {
    $emoji = if ($result.Status -eq "OK") { "✅" } 
             elseif ($result.Status -in @("FORBIDDEN", "NOT_FOUND")) { "⚠️ " } 
             else { "❌" }
    
    $codeStr = if ($result.Code) { "($($result.Code))" } else { "" }
    Write-Host "$emoji $($result.Name): $($result.Status) $codeStr"
}

Write-Host ""
Write-Host "Total: $successCount/$totalCount endpoints acessíveis" -ForegroundColor Cyan
Write-Host ""

# Diagnóstico
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "🔧 DIAGNÓSTICO" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host ""

if ($successCount -eq 0) {
    Write-Host "❌ PROBLEMA CRÍTICO: Nenhum endpoint acessível" -ForegroundColor Red
    Write-Host ""
    Write-Host "Possíveis causas:" -ForegroundColor Yellow
    Write-Host "  1. Firewall bloqueando conexões"
    Write-Host "  2. Proxy corporativo"
    Write-Host "  3. Problema de DNS"
    Write-Host "  4. Sem conexão com internet"
    Write-Host ""
    Write-Host "Soluções:" -ForegroundColor Yellow
    Write-Host "  - Verificar firewall/antivírus"
    Write-Host "  - Testar em outra rede (4G)"
    Write-Host "  - Verificar configurações de proxy"
}
elseif ($successCount -lt $totalCount) {
    Write-Host "⚠️  PARCIALMENTE ACESSÍVEL" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "Alguns endpoints não estão acessíveis."
    Write-Host "Isso pode ser normal (alguns endpoints requerem autenticação)."
}
else {
    Write-Host "✅ CONECTIVIDADE OK" -ForegroundColor Green
    Write-Host ""
    Write-Host "Todos os endpoints estão acessíveis."
    Write-Host "O problema do captcha pode ser:" -ForegroundColor Yellow
    Write-Host "  - Proteção anti-bot da Shopee"
    Write-Host "  - Problema específico do navegador"
    Write-Host "  - Cache/cookies corrompidos"
    Write-Host ""
    Write-Host "Tente:" -ForegroundColor Yellow
    Write-Host "  1. Limpar cache e cookies (Ctrl+Shift+Delete)"
    Write-Host "  2. Usar modo anônimo (Ctrl+Shift+N)"
    Write-Host "  3. Testar em outro navegador (Firefox, Edge)"
    Write-Host "  4. Desabilitar extensões (AdBlock, etc)"
    Write-Host "  5. Tentar em outro horário"
}

Write-Host ""
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host ""

# Teste adicional de DNS
Write-Host "🌐 Teste de DNS:" -ForegroundColor Cyan
try {
    $dns = Resolve-DnsName -Name "shopee.com.br" -ErrorAction Stop
    Write-Host "✅ DNS resolvendo corretamente: $($dns[0].IPAddress)" -ForegroundColor Green
} catch {
    Write-Host "❌ Problema ao resolver DNS da Shopee" -ForegroundColor Red
}

Write-Host ""
Write-Host "Pressione qualquer tecla para sair..."
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")
