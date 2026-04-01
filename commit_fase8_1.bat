@echo off
echo ===========================================
echo  COMMIT FASE 8.1 - Repricing Engine
echo ===========================================
echo.

cd /d "%~dp0"

echo [1/3] Adicionando arquivos da Fase 8.1...
git add modulo03_inteligencia_marketplace/services/coletor_preco.py
git add modulo03_inteligencia_marketplace/services/analise_mercado.py
git add modulo03_inteligencia_marketplace/services/sugestor_preco.py
git add modulo03_inteligencia_marketplace/services/alertas.py
git add modulo03_inteligencia_marketplace/api/main.py

echo.
echo [2/3] Criando commit...
git commit -m "Fase 8.1: Repricing Engine - Motor de Precificacao Inteligente

Implementacoes:
- services/coletor_preco.py: Scraper de precos de concorrentes
- coletor_preco.py: ColetorPrecoMercadoLivre com API publica ML
- coletor_preco.py: ColetorPrecoMultiMarketplace para multiplas fontes
- coletor_preco.py: CachePrecos com TTL configuravel
- services/analise_mercado.py: Analise de mercado e estatisticas
- analise_mercado.py: AnalisadorMercado com posicao relativa e tendencias
- analise_mercado.py: Identificacao de anomalias e outliers
- analise_mercado.py: Analise de concorrencia e elasticidade-preco
- services/sugestor_preco.py: Algoritmo de sugestao de preco otimo
- sugestor_preco.py: 6 estrategias: maximizar_margem, maximizar_volume, competitivo, medio, penetracao, skimming
- sugestor_preco.py: CalculadoraMargem com taxas de marketplace
- sugestor_preco.py: Score de confianca baseado em dados e margem
- services/alertas.py: Sistema completo de alertas
- alertas.py: RegrasAlerta com verificacoes automaticas
- alertas.py: GerenciadorAlertas com persistencia e callbacks
- alertas.py: Tipos: oportunidade_preco, risco_preco_alto, margem_baixa, tendencias
- api/main.py: Endpoints POST /preco/coletar, POST /preco/sugerir
- api/main.py: Endpoints GET /alertas, POST /alertas/{id}/lido

Features:
- Coleta automatica de precos de concorrentes (Mercado Livre)
- Estatisticas de mercado: min, max, media, mediana, dispersao
- Sugestao de preco com base em estrategia selecionada
- 6 estrategias de pricing: margem, volume, competitivo, medio, penetracao, premium
- Alertas automaticos de oportunidades e riscos
- Cache de precos para performance
- Persistencia de historico de precos
- Analise de tendencias de mercado
- Calculo de elasticidade-preco
- Notificacoes de margem negativa ou baixa
- API REST completa para pricing

Beneficios:
- Precificacao baseada em dados reais de mercado
- Maximizacao de margem ou volume conforme estrategia
- Alertas proativos sobre oportunidades e riscos
- Visibilidade completa da concorrencia"

echo.
echo [3/3] Status do commit:
git log --oneline -1

echo.
echo ===========================================
echo  COMMIT CONCLUIDO!
echo ===========================================
pause
