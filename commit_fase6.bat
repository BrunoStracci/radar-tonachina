@echo off
chcp 65001 >nul
echo ===========================================
echo  COMMIT FASE 6 - Producao-Ready
echo ===========================================
echo.

cd /d "%~dp0"

echo [1/4] Verificando status...
git status --short

echo.
echo [2/4] Adicionando arquivos...
git add modulo03_inteligencia_marketplace/adapters/database/simple_auth.py
git add modulo03_inteligencia_marketplace/tests/test_fase6_producao_ready.py
git add modulo03_inteligencia_marketplace/api/auth.py
git add modulo03_inteligencia_marketplace/.env.example
git add modulo03_inteligencia_marketplace/api/main.py
git add modulo03_inteligencia_marketplace/pytest.ini

echo.
echo [3/4] Criando commit...
git commit -m "Fase 6: Producao-Ready - Auth persistente simples, health check, segredos

Implementacoes:
- simple_auth.py: Auth persistente para 1 usuario (hash PBKDF2 + salt)
- api/auth.py: Atualizado para usar auth persistente
- api/main.py: Health check detalhado com status de todos componentes  
- .env.example: Documentacao de seguranca para SECRET_KEY
- pytest.ini: Marker fase6 adicionado
- test_fase6_producao_ready.py: ~30 testes cobrindo auth, tokens, health

Features:
- Senha segura com hash PBKDF2 e salt aleatorio
- Persistencia em JSON (dados/.auth.json)
- Deteccao de senha padrao (needs_password_change)
- Health check com pipeline, cache, database e auth
- ~30 testes automatizados"

echo.
echo [4/4] Push para origin...
git push origin main

echo.
echo ===========================================
echo  COMMIT CONCLUIDO!
echo ===========================================
pause
