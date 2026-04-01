@echo off
echo ===========================================
echo  COMMIT FASE 7.3 - Matching Visual CLIP
echo ===========================================
echo.

cd /d "%~dp0"

echo [1/3] Adicionando arquivos da Fase 7.3...
git add modulo03_inteligencia_marketplace/services/pareador_visual.py
git add modulo03_inteligencia_marketplace/tests/test_matching_visual.py
git add modulo03_inteligencia_marketplace/api/main.py
git add modulo03_inteligencia_marketplace/api/auth.py

echo.
echo [2/3] Criando commit...
git commit -m "Fase 7.3: Matching Visual com CLIP - Comparação produto-a-produto por imagem

Implementacoes:
- services/pareador_visual.py: Servico de matching visual usando CLIP
- services/pareador_visual.py: gerar_embedding_imagem() com download e processamento
- services/pareador_visual.py: calcular_similaridade_visual() entre duas imagens
- services/pareador_visual.py: encontrar_matches_visuais() para busca por imagem
- services/pareador_visual.py: comparar_produto_marketplace() com score combinado texto+visual
- services/pareador_visual.py: batch_processar_imagens() para processamento eficiente
- api/main.py: Endpoint POST /matching-visual com request/response models
- api/main.py: Suporte a threshold, top_k, pesos configuraveis
- api/main.py: Score combinado (visual + texto) quando titulo fornecido
- api/auth.py: Adicionado require_user e require_admin dependencies
- tests/test_matching_visual.py: 15+ testes para endpoint e regras de negocio

Features:
- Matching visual produto-a-produto usando embeddings CLIP
- Comparação de imagens do marketplace com fornecedores
- Score combinado: peso_visual (0-1) + peso_texto (0-1)
- Suporte a batch processing de imagens
- Timeout configuravel no download de imagens
- Cache de embeddings via ModelManager
- API endpoint com documentacao completa"

echo.
echo [3/3] Status do commit:
git log --oneline -1

echo.
echo ===========================================
echo  COMMIT CONCLUIDO!
echo ===========================================
pause
