# 🧪 Guia de Testes - Sistema de Consolidação

## 📋 Índice

1. [Visão Geral](#visão-geral)
2. [Instalação](#instalação)
3. [Executando Testes](#executando-testes)
4. [Estrutura de Testes](#estrutura-de-testes)
5. [Cobertura de Código](#cobertura-de-código)
6. [Escrevendo Novos Testes](#escrevendo-novos-testes)
7. [CI/CD](#cicd)
8. [Troubleshooting](#troubleshooting)

---

## 🎯 Visão Geral

Suite completa de testes automatizados com **100+ testes** cobrindo:
- ✅ Segurança (autenticação, validação, SSRF, path traversal)
- ✅ API endpoints (públicos e protegidos)
- ✅ Rate limiting
- ✅ Connection pool (thread-safety)
- ✅ Validadores de entrada
- ✅ Componentes críticos

**Meta de cobertura**: > 70%

---

## 📦 Instalação

### 1. Instalar Dependências de Teste

```bash
pip install -r requirements.txt
```

Dependências de teste incluídas:
- `pytest>=7.4.0` - Framework de testes
- `pytest-cov>=4.1.0` - Cobertura de código
- `pytest-asyncio>=0.21.0` - Testes assíncronos
- `pytest-mock>=3.11.0` - Mocking
- `httpx>=0.24.0` - Cliente HTTP para testes

### 2. Verificar Instalação

```bash
pytest --version
```

---

## 🚀 Executando Testes

### Executar Todos os Testes

```bash
pytest
```

### Executar com Verbosidade

```bash
pytest -v
```

### Executar Testes Específicos

```bash
# Por arquivo
pytest tests/test_validators.py

# Por classe
pytest tests/test_auth.py::TestAuthentication

# Por função
pytest tests/test_auth.py::TestAuthentication::test_login_success

# Por marker
pytest -m security
pytest -m api
pytest -m unit
```

### Executar com Cobertura

```bash
# Relatório no terminal
pytest --cov=. --cov-report=term-missing

# Gerar relatório HTML
pytest --cov=. --cov-report=html

# Abrir relatório
# Windows
start htmlcov/index.html

# Linux/Mac
open htmlcov/index.html
```

### Executar Apenas Testes Rápidos

```bash
# Pula testes marcados como 'slow'
pytest -m "not slow"
```

### Executar em Paralelo

```bash
# Instalar plugin
pip install pytest-xdist

# Executar com 4 workers
pytest -n 4
```

---

## 📁 Estrutura de Testes

```
tests/
├── __init__.py
├── conftest.py                    # Fixtures compartilhadas
├── test_validators.py             # Testes de validação (40+ testes)
├── test_auth.py                   # Testes de autenticação (15+ testes)
├── test_rate_limiter.py           # Testes de rate limiting (12+ testes)
├── test_connection_pool.py        # Testes de connection pool (15+ testes)
├── test_api_endpoints.py          # Testes de API (25+ testes)
└── README_TESTES.md               # Este arquivo
```

### Fixtures Disponíveis (conftest.py)

```python
# Configurações
test_settings          # Settings de teste

# Database
test_db_path          # Path temporário para DB

# Produtos
mock_produto          # Produto de teste
mock_produtos_lista   # Lista de produtos

# API
api_client            # Cliente FastAPI TestClient
auth_token            # Token JWT válido
auth_headers          # Headers com autenticação

# Arquivos
mock_csv_file         # CSV de teste
```

---

## 📊 Cobertura de Código

### Visualizar Cobertura

```bash
# Gerar relatório
pytest --cov=. --cov-report=html

# Abrir no navegador
start htmlcov/index.html
```

### Cobertura por Módulo

```bash
pytest --cov=api --cov=core --cov=services --cov-report=term
```

### Falhar se Cobertura < 70%

```bash
pytest --cov=. --cov-fail-under=70
```

### Arquivos Excluídos da Cobertura

Configurado em `pytest.ini`:
- `*/tests/*`
- `*/test_*.py`
- `*/__pycache__/*`
- `*/venv/*`
- `setup.py`

---

## ✍️ Escrevendo Novos Testes

### Template Básico

```python
"""
Descrição do módulo de teste
"""

import pytest
from modulo import funcao_a_testar


class TestMinhaFuncionalidade:
    """Testes da funcionalidade X"""
    
    def test_caso_sucesso(self):
        """Testa comportamento esperado"""
        resultado = funcao_a_testar(entrada_valida)
        assert resultado == esperado
    
    def test_caso_erro(self):
        """Testa tratamento de erro"""
        with pytest.raises(MinhaException):
            funcao_a_testar(entrada_invalida)
    
    @pytest.mark.slow
    def test_caso_lento(self):
        """Testa operação demorada"""
        # Marca como slow para poder pular
        pass
```

### Usando Fixtures

```python
def test_com_fixture(mock_produto, test_db_path):
    """Usa fixtures do conftest.py"""
    assert mock_produto.id_interno == "TEST001"
    assert test_db_path.exists()
```

### Testando API

```python
@pytest.mark.api
def test_meu_endpoint(api_client, auth_headers):
    """Testa endpoint da API"""
    response = api_client.post(
        "/meu-endpoint",
        json={"campo": "valor"},
        headers=auth_headers
    )
    
    assert response.status_code == 200
    assert "resultado" in response.json()
```

### Testando Exceções

```python
def test_excecao_especifica():
    """Testa exceção específica"""
    from core.exceptions import ValidationError
    
    with pytest.raises(ValidationError) as exc_info:
        funcao_que_deve_falhar()
    
    assert "mensagem esperada" in str(exc_info.value)
```

### Testando Async

```python
@pytest.mark.asyncio
async def test_funcao_async():
    """Testa função assíncrona"""
    resultado = await funcao_async()
    assert resultado is not None
```

### Parametrização

```python
@pytest.mark.parametrize("entrada,esperado", [
    (1, 2),
    (2, 4),
    (3, 6),
])
def test_parametrizado(entrada, esperado):
    """Testa múltiplos casos"""
    assert funcao(entrada) == esperado
```

---

## 🏷️ Markers Disponíveis

Configurados em `pytest.ini`:

```python
@pytest.mark.unit          # Testes unitários
@pytest.mark.integration   # Testes de integração
@pytest.mark.security      # Testes de segurança
@pytest.mark.slow          # Testes lentos (ML, etc)
@pytest.mark.api           # Testes de API
```

### Executar por Marker

```bash
pytest -m security        # Apenas testes de segurança
pytest -m "api and not slow"  # API, mas não lentos
```

---

## 🔄 CI/CD

### GitHub Actions

Criar `.github/workflows/tests.yml`:

```yaml
name: Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    
    steps:
    - uses: actions/checkout@v3
    
    - name: Set up Python
      uses: actions/setup-python@v4
      with:
        python-version: '3.10'
    
    - name: Install dependencies
      run: |
        pip install -r requirements.txt
    
    - name: Run tests
      run: |
        pytest --cov=. --cov-report=xml --cov-fail-under=70
    
    - name: Upload coverage
      uses: codecov/codecov-action@v3
      with:
        file: ./coverage.xml
```

### GitLab CI

Criar `.gitlab-ci.yml`:

```yaml
test:
  image: python:3.10
  script:
    - pip install -r requirements.txt
    - pytest --cov=. --cov-report=term --cov-fail-under=70
  coverage: '/TOTAL.*\s+(\d+%)$/'
```

### Pre-commit Hook

Criar `.git/hooks/pre-commit`:

```bash
#!/bin/bash
pytest -m "not slow" --cov-fail-under=70
```

---

## 🐛 Troubleshooting

### Problema: Testes Falhando por Timeout

**Solução**: Aumentar timeout ou marcar como slow

```python
@pytest.mark.slow
@pytest.mark.timeout(60)  # Requer pytest-timeout
def test_operacao_lenta():
    pass
```

### Problema: Fixtures Não Encontradas

**Solução**: Verificar que `conftest.py` está no lugar certo

```bash
tests/
├── conftest.py  # ✅ Aqui
└── test_*.py
```

### Problema: Import Errors

**Solução**: Adicionar diretório ao PYTHONPATH

```bash
export PYTHONPATH="${PYTHONPATH}:$(pwd)"
pytest
```

Ou no código:

```python
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
```

### Problema: Database Locked

**Solução**: Usar fixtures com cleanup

```python
@pytest.fixture
def clean_db(test_db_path):
    yield test_db_path
    # Cleanup
    if test_db_path.exists():
        test_db_path.unlink()
```

### Problema: Testes Lentos

**Soluções**:
1. Executar em paralelo: `pytest -n 4`
2. Pular testes lentos: `pytest -m "not slow"`
3. Usar cache: `pytest --cache-clear` (limpar) ou `pytest --lf` (last failed)

### Problema: Cobertura Baixa

**Soluções**:
1. Identificar gaps: `pytest --cov=. --cov-report=html`
2. Adicionar testes para módulos não cobertos
3. Remover código morto

---

## 📈 Estatísticas de Testes

### Resumo Atual

| Categoria | Testes | Cobertura |
|-----------|--------|-----------|
| Validadores | 40+ | ~95% |
| Autenticação | 15+ | ~90% |
| Rate Limiting | 12+ | ~85% |
| Connection Pool | 15+ | ~90% |
| API Endpoints | 25+ | ~80% |
| **TOTAL** | **100+** | **~85%** |

### Tempo de Execução

- Testes rápidos: ~5s
- Todos os testes: ~30s
- Com cobertura: ~45s

---

## 🎯 Próximos Passos

### Testes Adicionais Recomendados

1. **Testes de Carga**
   ```bash
   pip install locust
   # Criar locustfile.py
   ```

2. **Testes de Mutação**
   ```bash
   pip install mutmut
   mutmut run
   ```

3. **Testes de Segurança**
   ```bash
   pip install bandit safety
   bandit -r .
   safety check
   ```

4. **Testes E2E**
   ```bash
   pip install playwright
   playwright install
   ```

---

## 📚 Recursos

- [Pytest Documentation](https://docs.pytest.org/)
- [Pytest Best Practices](https://docs.pytest.org/en/stable/goodpractices.html)
- [FastAPI Testing](https://fastapi.tiangolo.com/tutorial/testing/)
- [Coverage.py](https://coverage.readthedocs.io/)

---

## ✅ Checklist de Qualidade

Antes de fazer commit:

- [ ] Todos os testes passam: `pytest`
- [ ] Cobertura > 70%: `pytest --cov-fail-under=70`
- [ ] Sem warnings: `pytest -W error`
- [ ] Código formatado: `black .`
- [ ] Linting OK: `flake8 .`
- [ ] Type checking: `mypy .`

---

**Última atualização**: 30/03/2026
**Versão**: 1.0.0
