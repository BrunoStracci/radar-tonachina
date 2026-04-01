@echo off
echo ===========================================
echo  COMMIT FASE 9.1 - Testes End-to-End
echo ===========================================
echo.

cd /d "%~dp0"

echo [1/3] Adicionando arquivos da Fase 9.1...
git add modulo03_inteligencia_marketplace/tests/test_e2e.py
git add modulo03_inteligencia_marketplace/tests/locustfile.py
git add modulo03_inteligencia_marketplace/setup.cfg

echo.
echo [2/3] Criando commit...
git commit -m "Fase 9.1: Testes End-to-End (E2E), Carga e Mutacao

Implementacoes:
- tests/test_e2e.py: Testes E2E completos
- test_e2e.py::TestE2EFluxoCompleto: Fluxo fornecedor → consolidação → categorização → exportação
- test_e2e.py::TestE2EArbitragem: Fluxo de arbitragem com dados simulados
- test_e2e.py::TestE2EAPICompleta: API com autenticação integrada
- test_e2e.py::TestE2EPerformance: Métricas de performance
- tests/locustfile.py: Testes de carga com Locust
- locustfile.py::APIUser: Simulação de uso real da API
- locustfile.py::HeavyUser: Teste de stress e carga intensa
- setup.cfg: Configuração de testes de mutação (Mutmut)

Features:
- E2E: Consolidação completa com validação de dados
- E2E: Arbitragem com cálculo de margens
- E2E: API com login, health check, endpoints protegidos
- Carga: Simulação de 5-200 usuários simultâneos
- Carga: Testes de smoke, carga, stress e pico
- Mutacao: Configuração para validar qualidade dos testes
- Mutacao: Meta de 80%+ de mutações mortas"

echo.
echo [3/3] Status do commit:
git log --oneline -1

echo.
echo ===========================================
echo  COMMIT CONCLUIDO!
echo ===========================================
pause
