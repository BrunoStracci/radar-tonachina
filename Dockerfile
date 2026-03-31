# Dockerfile - Radar Tonachina API
# Multi-stage build para otimização de tamanho

# ==================== STAGE 1: Builder ====================
FROM python:3.11-slim as builder

# Instala dependências de build
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    git \
    && rm -rf /var/lib/apt/lists/*

# Define diretório de trabalho
WORKDIR /build

# Copia requirements primeiro (para cache eficiente)
COPY modulo03_inteligencia_marketplace/requirements.txt .

# Cria virtual environment e instala dependências
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# ==================== STAGE 2: Runtime ====================
FROM python:3.11-slim as runtime

# Labels
LABEL maintainer="Radar Tonachina Team"
LABEL description="API de Consolidação e Arbitragem de Produtos"
LABEL version="1.0.0"

# Instala dependências de runtime
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copia virtual environment do builder
COPY --from=builder /opt/venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Cria usuário não-root para segurança
RUN groupadd -r appgroup && useradd -r -g appgroup appuser

# Define diretório de trabalho
WORKDIR /app

# Cria diretórios necessários
RUN mkdir -p /app/dados /app/logs && \
    chown -R appuser:appgroup /app

# Copia código da aplicação
COPY --chown=appuser:appgroup modulo03_inteligencia_marketplace/ .

# Copia dados (se existirem)
COPY --chown=appuser:appgroup dados/ /app/dados/ 2>/dev/null || true

# Define usuário não-root
USER appuser

# Variáveis de ambiente
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/app
ENV ENVIRONMENT=production
ENV PORT=8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# Expõe porta
EXPOSE 8000

# Comando de inicialização
CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2", "--log-level", "info"]
