# CI/CD - Integração Contínua e Deploy

Este documento descreve a infraestrutura de CI/CD do projeto Radar Tonachina.

## 📋 Índice

- [Visão Geral](#visão-geral)
- [GitHub Actions](#github-actions)
- [Docker](#docker)
- [Deploy](#deploy)
- [Monitoramento](#monitoramento)
- [Troubleshooting](#troubleshooting)

---

## Visão Geral

### Pipeline CI/CD

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│   Push/PR   │────▶│     CI      │────▶│     CD      │────▶│   Deploy    │
│   (GitHub)  │     │  (Testes)   │     │  (Build)    │     │  (Produção) │
└─────────────┘     └─────────────┘     └─────────────┘     └─────────────┘
                           │                   │                   │
                    ┌──────┴──────┐     ┌──────┴──────┐     ┌──────┴──────┐
                    │  • Lint     │     │  • Docker   │     │  • Staging  │
                    │  • Testes   │     │  • Push     │     │  • Produção │
                    │  • Segurança│     │  • Release  │     │  • Health   │
                    └─────────────┘     └─────────────┘     └─────────────┘
```

---

## GitHub Actions

### Workflows

| Workflow | Arquivo | Descrição | Gatilho |
|----------|---------|-----------|---------|
| **CI** | `.github/workflows/ci.yml` | Testes automatizados | Push/PR em main/develop |
| **CD** | `.github/workflows/cd.yml` | Deploy automático | Push em main |

### CI - Continuous Integration

O workflow de CI executa:

1. **Lint e Formatação**
   ```bash
   black --check modulo03_inteligencia_marketplace/
   flake8 modulo03_inteligencia_marketplace/
   ```

2. **Testes Unitários**
   ```bash
   pytest tests/ -v -m "not e2e and not slow"
   ```

3. **Testes de Segurança**
   ```bash
   bandit -r modulo03_inteligencia_marketplace/
   ```

4. **Build Docker**
   ```bash
   docker build -t radar-tonachina:${{ github.sha }} .
   ```

### CD - Continuous Deployment

O workflow de CD:

1. **Build e Push da Imagem**
   - Tag: `staging-latest`, `prod-latest`, `v{version}`
   - Registry: GitHub Container Registry (ghcr.io)

2. **Deploy em Staging**
   - Ambiente: `staging`
   - Health check automático
   - Rollback automático em falha

3. **Deploy em Produção**
   - Requer aprovação manual
   - Cria release no GitHub
   - Backup automático do banco

---

## Docker

### Dockerfile

Multi-stage build para otimização:

```dockerfile
# Stage 1: Builder
FROM python:3.11-slim as builder
# Instala dependências

# Stage 2: Runtime  
FROM python:3.11-slim as runtime
# Apenas runtime essentials
```

**Características:**
- Multi-stage (menor tamanho final)
- Usuário não-root (segurança)
- Health check integrado
- Cache eficiente de layers

### Docker Compose

Stack completa:

```yaml
services:
  api:          # API FastAPI
  redis:        # Cache
  nginx:        # Reverse proxy
  prometheus:   # Métricas
  grafana:      # Dashboards
  watchtower:   # Auto-update
```

**Uso:**

```bash
# Desenvolvimento
docker-compose up -d

# Produção
docker-compose -f docker-compose.yml up -d

# Logs
docker-compose logs -f api

# Restart
docker-compose restart api
```

---

## Deploy

### Deploy Automático (GitHub Actions)

Deploy ocorre automaticamente em push para `main`:

```
main ──▶ CI ──▶ Build ──▶ Staging ──▶ (Aprovação) ──▶ Production
```

### Deploy Manual (Script)

```bash
# Deploy em staging
./scripts/deploy.sh staging

# Deploy em produção
./scripts/deploy.sh production

# Deploy com tag específica
./scripts/deploy.sh production v1.2.3
```

**O que o script faz:**
1. Pre-deploy checks (docker, espaço em disco)
2. Backup dos dados
3. Pull das imagens
4. Deploy com zero-downtime
5. Health check
6. Rollback automático em falha

### Rollback

```bash
# Rollback manual
./scripts/deploy.sh staging previous

# Ou restaurar backup
cd backups/20240331_120000/
cp -r dados /app/
docker-compose restart api
```

---

## Monitoramento

### Health Checks

- **API**: `http://localhost:8000/health`
- **Redis**: `redis-cli ping`
- **Nginx**: `curl http://localhost/nginx_status`

### Métricas (Prometheus)

Acessível em: `http://localhost:9090`

Métricas coletadas:
- Requests por segundo
- Latência (p50, p95, p99)
- Taxa de erro
- Uso de recursos

### Dashboards (Grafana)

Acessível em: `http://localhost:3000`

Dashboards pré-configurados:
- API Performance
- System Resources
- Business Metrics

---

## Troubleshooting

### Problemas Comuns

#### Container não inicia

```bash
# Verificar logs
docker-compose logs api

# Verificar health
curl http://localhost:8000/health

# Verificar recursos
docker stats
```

#### Deploy falhou

```bash
# Verificar status
docker-compose ps

# Rollback manual
docker-compose down
docker-compose up -d

# Restaurar backup
./scripts/deploy.sh staging --rollback
```

#### Testes falham no CI

```bash
# Rodar localmente
pytest tests/ -v

# Verificar lint
black --check .
flake8 .

# Com Docker
docker-compose -f docker-compose.test.yml up --abort-on-container-exit
```

### Comandos Úteis

```bash
# Ver status
docker-compose ps
docker-compose top

# Logs
docker-compose logs -f --tail=100 api

# Shell no container
docker-compose exec api /bin/bash

# Limpeza
docker system prune -f
docker volume prune -f

# Restart limpo
docker-compose down -v
docker-compose up -d
```

---

## Variáveis de Ambiente

### Produção (.env)

```bash
# API
SECRET_KEY=your-secret-key-here
ENVIRONMENT=production
LOG_LEVEL=info

# Database
DATABASE_URL=sqlite:///app/dados/database.db

# Redis
REDIS_URL=redis://redis:6379/0

# Email (para alertas)
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=alerts@radar-tonachina.com
SMTP_PASSWORD=your-app-password

# Webhooks
DEPLOY_WEBHOOK=https://hooks.slack.com/services/...
ALERT_WEBHOOK=https://hooks.slack.com/services/...
```

---

## Boas Práticas

1. **Sempre teste localmente antes de push**
   ```bash
   docker-compose up --build
   pytest
   ```

2. **Nunca commit credenciais**
   - Use `.env.example` para templates
   - Use GitHub Secrets para CI/CD

3. **Monitore após deploy**
   ```bash
   watch -n 5 'curl -s http://localhost:8000/health'
   ```

4. **Mantenha backups**
   - Backup automático antes de deploy
   - Retenção: 7 dias

5. **Use feature branches**
   ```bash
   git checkout -b feature/nova-funcionalidade
   # ... desenvolve ...
   git push origin feature/nova-funcionalidade
   # Cria PR, passa CI, merge
   ```

---

## Referências

- [GitHub Actions Docs](https://docs.github.com/en/actions)
- [Docker Docs](https://docs.docker.com/)
- [Docker Compose Docs](https://docs.docker.com/compose/)
- [FastAPI Deployment](https://fastapi.tiangolo.com/deployment/)
