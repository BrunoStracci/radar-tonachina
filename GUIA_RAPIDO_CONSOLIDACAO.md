# 🚀 Guia Rápido - Sistema de Consolidação de Fornecedores

## ⚡ Início Rápido (5 minutos)

### 1. Instalar Dependências

```bash
cd modulo03_inteligencia_marketplace
pip install -r requirements.txt
```

### 2. Executar Exemplo Completo

```bash
python exemplo_uso_completo.py
```

Isso irá:
- ✅ Consolidar dados do Emilar (e outros fornecedores configurados)
- ✅ Categorizar automaticamente usando ML
- ✅ Indexar em database vetorial
- ✅ Gerar arquivos: `produtos_unificados.json` e `produtos_unificados.csv`

### 3. Verificar Resultados

```bash
# Ver estatísticas
cat dados/estatisticas_consolidacao.json

# Ver produtos unificados
cat dados/produtos_unificados.csv
```

## 📋 Próximos Passos

### Adicionar Mais Fornecedores

Edite `exemplo_uso_completo.py` e adicione seus CSVs:

```python
arquivos_fornecedores = [
    (ROOT_DIR / "modulo02_motor_de_busca/dados/planilhas/emilar/fornecedor_emilar.csv", "emilar"),
    (ROOT_DIR / "modulo02_motor_de_busca/dados/planilhas/clink/fornecedor_clink.csv", "clink"),
    (ROOT_DIR / "modulo02_motor_de_busca/dados/planilhas/zeinimport/fornecedor_zeinimport.csv", "zeinimport"),
]
```

### Buscar Produtos

```python
from modulo03_inteligencia_marketplace.services.pipeline_consolidacao import PipelineConsolidacao

pipeline = PipelineConsolidacao(...)
resultados = pipeline.buscar_produto("garrafa térmica", n_resultados=10)

for r in resultados:
    print(f"{r['metadados']['titulo']} - R$ {r['metadados']['preco']:.2f}")
```

### Matching com Marketplace

```python
from modulo03_inteligencia_marketplace.adapters.database.database_vetorial import QueryOptimizer

optimizer = QueryOptimizer(pipeline.db_vetorial)

# Busca fornecedores para produto Shopee
candidatos = optimizer.buscar_produtos_marketplace(
    query_texto="Garrafa Térmica Inox 1L",
    modelo_embedding=pipeline.categorizador.modelo_texto,
    marketplace="shopee",
    preco_max=30.00,
    n_resultados=10
)
```

## 🔄 Automação (Atualização Horária)

### Criar Script de Atualização

Crie `atualizar_fornecedores.py`:

```python
from modulo03_inteligencia_marketplace.services.pipeline_consolidacao import (
    PipelineConsolidacao, PipelineIncrementalHorario
)

pipeline = PipelineConsolidacao(...)
pipeline_incremental = PipelineIncrementalHorario(
    pipeline=pipeline,
    caminho_cache="dados/cache_arquivos.json"
)

arquivos = [...]  # Seus fornecedores
stats = pipeline_incremental.processar_incremental(arquivos)
```

### Agendar no Windows

```powershell
# PowerShell como Administrador
$action = New-ScheduledTaskAction -Execute "python" -Argument "C:\path\to\atualizar_fornecedores.py"
$trigger = New-ScheduledTaskTrigger -Once -At (Get-Date) -RepetitionInterval (New-TimeSpan -Hours 1)
Register-ScheduledTask -Action $action -Trigger $trigger -TaskName "AtualizacaoFornecedores"
```

## 📊 Arquivos Gerados

| Arquivo | Descrição |
|---------|-----------|
| `produtos_unificados.json` | Todos os produtos com dados completos |
| `produtos_unificados.csv` | Versão simplificada para Excel |
| `estatisticas_consolidacao.json` | Métricas do processamento |
| `database_vetorial/` | ChromaDB para buscas rápidas |
| `cache_arquivos.json` | Cache para atualização incremental |

## 🎯 Principais Funcionalidades

### ✅ O que o sistema faz

1. **Unifica dados heterogêneos** - Consolida campos diferentes de cada fornecedor
2. **Categoriza automaticamente** - Shopee + Mercado Livre usando ML
3. **Busca semântica** - Encontra produtos similares por significado
4. **Matching inteligente** - Compara produtos marketplace com fornecedores
5. **Atualização incremental** - Processa apenas mudanças

### 🚀 Melhorias Implementadas

- **Schema flexível** - Suporta novos fornecedores facilmente
- **Embeddings pré-computados** - Query < 100ms para 100k+ produtos
- **MyPUF** - Fingerprint único para matching técnico
- **Score de confiança** - Identifica produtos que precisam revisão
- **Pipeline modular** - Fácil customização

## 📞 Ajuda Rápida

**Erro de instalação?**
```bash
pip install --upgrade pip
pip install -r requirements.txt
```

**Modelos ML não baixam?**
- Verifique conexão internet
- Modelos são baixados automaticamente na primeira execução (~1GB)

**ChromaDB lento?**
- Use SSD
- Aumente batch_size na indexação

**Categorização ruim?**
- Verifique qualidade dos títulos
- Considere usar CLIP para produtos visuais
- Ajuste threshold de revisão

## 📚 Documentação Completa

Ver `README_CONSOLIDACAO.md` para documentação detalhada.
