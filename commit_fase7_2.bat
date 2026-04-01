@echo off
echo ===========================================
echo  COMMIT FASE 7.2 - Categorizacao End-to-End
echo ===========================================
echo.

cd /d "%~dp0"

echo [1/3] Adicionando arquivos da Fase 7.2...
git add modulo03_inteligencia_marketplace/api/main.py
git add modulo03_inteligencia_marketplace/tests/test_categorizar_lote.py
git add modulo03_inteligencia_marketplace/docs/CATEGORIZACAO_ML.md
git add modulo03_inteligencia_marketplace/pytest.ini

echo.
echo [2/3] Criando commit...
git commit -m "Fase 7.2: Categorizacao ML End-to-End - Endpoint /categorizar-lote

Implementacoes:
- api/main.py: Endpoint POST /categorizar-lote para categorizar produtos consolidados
- api/main.py: Models CategorizarLoteRequest, ProdutoCategorizado, CategorizarLoteResponse
- api/main.py: Suporte a IDs especificos, force_reprocess, usar_imagem (CLIP)
- api/main.py: Documentacao completa no docstring do endpoint
- docs/CATEGORIZACAO_ML.md: Documentacao tecnica do sistema de categorizacao
- tests/test_categorizar_lote.py: 12 testes cobrindo endpoint, auth, regras de negocio
- pytest.ini: Marker fase7 adicionado

Features:
- Categorizacao de produtos ja consolidados via API
- Filtro por IDs especificos ou todos
- Flag force_reprocess para recategorizar
- Suporte a CLIP (usar_imagem)
- Retorno de estatisticas (taxa_sucesso, requerem_revisao)
- Documentacao completa do fluxo ML"

echo.
echo [3/3] Status do commit:
git log --oneline -1

echo.
echo ===========================================
echo  COMMIT CONCLUIDO!
echo ===========================================
pause
