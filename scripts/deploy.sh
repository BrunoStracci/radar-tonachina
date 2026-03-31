#!/bin/bash
# Script de Deploy Manual - Radar Tonachina
# 
# Uso: ./scripts/deploy.sh [staging|production]

set -e  # Sai em caso de erro

# Cores para output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configurações
ENVIRONMENT=${1:-staging}
IMAGE_TAG=${2:-latest}
COMPOSE_FILE="docker-compose.yml"
BACKUP_DIR="./backups/$(date +%Y%m%d_%H%M%S)"

# Validações
if [[ "$ENVIRONMENT" != "staging" && "$ENVIRONMENT" != "production" ]]; then
    echo -e "${RED}❌ Ambiente inválido. Use: staging ou production${NC}"
    exit 1
fi

echo -e "${BLUE}🚀 Iniciando deploy para ${ENVIRONMENT}...${NC}"

# ==================== PRE-DEPLOY ====================
echo -e "${YELLOW}📋 Pre-deploy checks...${NC}"

# Verifica se docker e docker-compose estão instalados
if ! command -v docker &> /dev/null; then
    echo -e "${RED}❌ Docker não instalado${NC}"
    exit 1
fi

if ! command -v docker-compose &> /dev/null; then
    echo -e "${RED}❌ Docker Compose não instalado${NC}"
    exit 1
fi

# Verifica se há espaço em disco
DISK_USAGE=$(df -h . | awk 'NR==2 {print $5}' | sed 's/%//')
if [ "$DISK_USAGE" -gt 80 ]; then
    echo -e "${YELLOW}⚠️  Atenção: Uso de disco em ${DISK_USAGE}%${NC}"
    read -p "Continuar mesmo assim? (y/N) " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
fi

# ==================== BACKUP ====================
echo -e "${YELLOW}💾 Criando backup...${NC}"
mkdir -p "$BACKUP_DIR"

# Backup do banco de dados
if [ -d "./dados" ]; then
    cp -r ./dados "$BACKUP_DIR/"
    echo -e "${GREEN}✓ Dados backup criado${NC}"
fi

# Backup das configurações
if [ -f ".env" ]; then
    cp .env "$BACKUP_DIR/"
    echo -e "${GREEN}✓ Config backup criado${NC}"
fi

# ==================== PULL IMAGES ====================
echo -e "${YELLOW}📥 Baixando imagens...${NC}"
docker-compose -f "$COMPOSE_FILE" pull

# ==================== DEPLOY ====================
echo -e "${YELLOW}🔄 Aplicando deploy...${NC}"

# Para os serviços (graceful shutdown)
echo "Parando serviços..."
docker-compose -f "$COMPOSE_FILE" stop -t 30

# Inicia os serviços
echo "Iniciando serviços..."
docker-compose -f "$COMPOSE_FILE" up -d

# ==================== HEALTH CHECK ====================
echo -e "${YELLOW}🏥 Health check...${NC}"

MAX_RETRIES=30
RETRY_COUNT=0
HEALTHY=false

while [ $RETRY_COUNT -lt $MAX_RETRIES ]; do
    if curl -sf http://localhost:8000/health > /dev/null 2>&1; then
        HEALTHY=true
        break
    fi
    
    RETRY_COUNT=$((RETRY_COUNT + 1))
    echo "Aguardando API... ($RETRY_COUNT/$MAX_RETRIES)"
    sleep 2
done

if [ "$HEALTHY" = true ]; then
    echo -e "${GREEN}✅ API está saudável!${NC}"
else
    echo -e "${RED}❌ API não respondeu ao health check${NC}"
    echo -e "${YELLOW}🔄 Iniciando rollback...${NC}"
    
    # Rollback
    docker-compose -f "$COMPOSE_FILE" down
    
    # Restaura backup
    if [ -d "$BACKUP_DIR/dados" ]; then
        cp -r "$BACKUP_DIR/dados" ./
    fi
    
    # Tenta subir versão anterior
    docker-compose -f "$COMPOSE_FILE" up -d
    
    exit 1
fi

# ==================== POST-DEPLOY ====================
echo -e "${YELLOW}🧹 Limpeza...${NC}"

# Remove containers antigos
docker system prune -f

# Limpa backups antigos (mantém últimos 7 dias)
find ./backups -type d -mtime +7 -exec rm -rf {} + 2>/dev/null || true

echo -e "${GREEN}✓ Deploy concluído com sucesso!${NC}"

# ==================== STATUS ====================
echo -e "${BLUE}📊 Status dos serviços:${NC}"
docker-compose -f "$COMPOSE_FILE" ps

echo -e "${BLUE}📈 Métricas:${NC}"
echo "- Ambiente: $ENVIRONMENT"
echo "- Timestamp: $(date)"
echo "- Backup: $BACKUP_DIR"
echo "- API Health: http://localhost:8000/health"
echo "- API Docs: http://localhost:8000/docs"

# Notificação (se webhook configurado)
if [ -n "$DEPLOY_WEBHOOK" ]; then
    curl -s -X POST "$DEPLOY_WEBHOOK" \
        -H "Content-Type: application/json" \
        -d "{\"text\":\"✅ Deploy para $ENVIRONMENT concluído com sucesso!\"}" \
        > /dev/null 2>&1 || true
fi

echo -e "${GREEN}🎉 Deploy finalizado!${NC}"
