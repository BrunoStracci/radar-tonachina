@echo off
echo ===========================================
echo  COMMIT FASE 9.2 - CI/CD Pipeline
echo ===========================================
echo.

cd /d "%~dp0"

echo [1/3] Adicionando arquivos da Fase 9.2...
git add .github/workflows/ci.yml
git add .github/workflows/cd.yml
git add Dockerfile
git add docker-compose.yml
git add scripts/deploy.sh
git add docs/CI_CD.md

echo.
echo [2/3] Criando commit...
git commit -m "Fase 9.2: CI/CD Pipeline - Integracao Continua e Deploy Automatico

Implementacoes:
- .github/workflows/ci.yml: Workflow de CI com lint, testes unitarios, seguranca
- .github/workflows/ci.yml: Testes com pytest, flake8, black, bandit
- .github/workflows/ci.yml: Build de imagem Docker e health check
- .github/workflows/cd.yml: Workflow de CD com deploy em staging e producao
- .github/workflows/cd.yml: Push para GitHub Container Registry (ghcr.io)
- .github/workflows/cd.yml: Aprovacao manual para producao e rollback automatico
- Dockerfile: Multi-stage build com Python 3.11 slim
- Dockerfile: Usuario nao-root, health check, otimizacao de camadas
- docker-compose.yml: Stack completo (API, Redis, Nginx, Prometheus, Grafana)
- docker-compose.yml: Watchtower para auto-update de containers
- scripts/deploy.sh: Script de deploy manual com backup e rollback
- docs/CI_CD.md: Documentacao completa de CI/CD

Features:
- CI: Testes automatizados em PRs e push para main/develop
- CI: Lint com flake8/black, seguranca com bandit
- CI: Build e teste de imagem Docker
- CD: Deploy automatico em staging, aprovacao para producao
- CD: Criacao de releases no GitHub
- Docker: Imagem otimizada, multi-stage, seguranca hardened
- Docker Compose: Stack completa com monitoring
- Deploy: Backup automatico, rollback em falha, health checks

Beneficios:
- Deploy confiavel e reproduzivel
- Testes automatizados previnem regressoes
- Containerizacao facilita escalabilidade
- Monitoramento integrado (Prometheus/Grafana)"

echo.
echo [3/3] Status do commit:
git log --oneline -1

echo.
echo ===========================================
echo  COMMIT CONCLUIDO!
echo ===========================================
pause
