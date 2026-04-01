"""
Exceções Customizadas - Substituem exceções genéricas

Hierarquia:
- ConsolidacaoException (base)
  - ValidationError
  - DatabaseError
  - MLModelError
  - FileProcessingError
  - AuthenticationError
"""


class ConsolidacaoException(Exception):
    """Exceção base para o sistema de consolidação"""

    def __init__(self, message: str, details: dict = None):
        """
        Args:
            message: Mensagem de erro
            details: Detalhes adicionais (dict)
        """
        self.message = message
        self.details = details or {}
        super().__init__(self.message)

    def to_dict(self) -> dict:
        """Serializa exceção para dict"""
        return {
            "error_type": self.__class__.__name__,
            "message": self.message,
            "details": self.details,
        }


class ValidationError(ConsolidacaoException):
    """Erro de validação de dados"""

    pass


class DatabaseError(ConsolidacaoException):
    """Erro de database (SQLite, ChromaDB)"""

    pass


class MLModelError(ConsolidacaoException):
    """Erro relacionado a modelos ML"""

    pass


class FileProcessingError(ConsolidacaoException):
    """Erro ao processar arquivos CSV"""

    pass


class AuthenticationError(ConsolidacaoException):
    """Erro de autenticação"""

    pass


class RateLimitError(ConsolidacaoException):
    """Erro de rate limit excedido"""

    pass


class CacheError(ConsolidacaoException):
    """Erro no cache de embeddings"""

    pass


class CategorizationError(ConsolidacaoException):
    """Erro na categorização de produtos"""

    pass


class EmbeddingError(ConsolidacaoException):
    """Erro ao gerar embeddings"""

    pass


class TimeoutError(ConsolidacaoException):
    """Timeout em operação"""

    pass


class RetryExhaustedError(ConsolidacaoException):
    """Tentativas de retry esgotadas"""

    pass
