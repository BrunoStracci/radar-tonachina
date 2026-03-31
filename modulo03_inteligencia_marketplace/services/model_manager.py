"""
Model Manager - Lazy Loading de Modelos ML

Funcionalidades:
- Lazy loading (carrega sob demanda)
- Singleton pattern (uma instância por modelo)
- Cache em memória
- Unload de modelos não usados
- Thread-safe
"""

import threading
from typing import Optional, Dict, Any
from pathlib import Path
import pickle
import sys

ROOT_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT_DIR))

from modulo03_inteligencia_marketplace.core.logger import get_logger
from modulo03_inteligencia_marketplace.core.exceptions import MLModelError

logger = get_logger(__name__)


class ModelManager:
    """
    Gerenciador de modelos ML com lazy loading
    
    Carrega modelos apenas quando necessário e mantém em cache
    """
    
    _instance = None
    _lock = threading.Lock()
    
    def __new__(cls):
        """Singleton pattern"""
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        """Inicializa gerenciador"""
        if self._initialized:
            return
        
        self._models: Dict[str, Any] = {}
        self._model_lock = threading.Lock()
        self._initialized = True
        
        logger.info("Model Manager inicializado (lazy loading ativo)")
    
    def get_sentence_transformer(self, model_name: str = "paraphrase-multilingual-mpnet-base-v2"):
        """
        Obtém modelo Sentence Transformer (lazy loading)
        
        Args:
            model_name: Nome do modelo
        
        Returns:
            Modelo carregado
        """
        cache_key = f"sentence_transformer_{model_name}"
        
        # Verifica se já está em cache
        if cache_key in self._models:
            logger.debug(f"Modelo {model_name} obtido do cache")
            return self._models[cache_key]
        
        # Carrega modelo (thread-safe)
        with self._model_lock:
            # Double-check após obter lock
            if cache_key in self._models:
                return self._models[cache_key]
            
            logger.info(f"Carregando modelo Sentence Transformer: {model_name}")
            
            try:
                from sentence_transformers import SentenceTransformer
                
                model = SentenceTransformer(model_name)
                self._models[cache_key] = model
                
                logger.info(
                    f"Modelo {model_name} carregado com sucesso",
                    extra={"extra_data": {"dimensoes": 384}}
                )
                
                return model
            
            except Exception as e:
                logger.error(
                    f"Erro ao carregar modelo {model_name}: {e}",
                    exc_info=True
                )
                raise MLModelError(
                    f"Falha ao carregar Sentence Transformer: {e}",
                    details={"model_name": model_name}
                )
    
    def get_clip_model(self, model_name: str = "openai/clip-vit-base-patch32"):
        """
        Obtém modelo CLIP (lazy loading)
        
        Args:
            model_name: Nome do modelo
        
        Returns:
            Tupla (modelo, processor)
        """
        cache_key = f"clip_{model_name}"
        
        if cache_key in self._models:
            logger.debug(f"Modelo CLIP {model_name} obtido do cache")
            return self._models[cache_key]
        
        with self._model_lock:
            if cache_key in self._models:
                return self._models[cache_key]
            
            logger.info(f"Carregando modelo CLIP: {model_name}")
            
            try:
                from transformers import CLIPProcessor, CLIPModel
                
                model = CLIPModel.from_pretrained(model_name)
                processor = CLIPProcessor.from_pretrained(model_name)
                
                self._models[cache_key] = (model, processor)
                
                logger.info(
                    f"Modelo CLIP {model_name} carregado com sucesso",
                    extra={"extra_data": {"dimensoes": 512}}
                )
                
                return (model, processor)
            
            except Exception as e:
                logger.error(
                    f"Erro ao carregar CLIP {model_name}: {e}",
                    exc_info=True
                )
                raise MLModelError(
                    f"Falha ao carregar CLIP: {e}",
                    details={"model_name": model_name}
                )
    
    def unload_model(self, model_key: str):
        """
        Remove modelo da memória
        
        Args:
            model_key: Chave do modelo no cache
        """
        with self._model_lock:
            if model_key in self._models:
                del self._models[model_key]
                logger.info(f"Modelo {model_key} removido da memória")
    
    def unload_all(self):
        """Remove todos os modelos da memória"""
        with self._model_lock:
            count = len(self._models)
            self._models.clear()
            logger.info(f"{count} modelos removidos da memória")
    
    def get_loaded_models(self) -> list:
        """Retorna lista de modelos carregados"""
        return list(self._models.keys())
    
    def get_memory_usage(self) -> Dict[str, Any]:
        """Retorna estimativa de uso de memória"""
        import sys
        
        total_size = 0
        models_info = {}
        
        for key, model in self._models.items():
            size = sys.getsizeof(model)
            total_size += size
            models_info[key] = {
                "size_mb": round(size / (1024 * 1024), 2)
            }
        
        return {
            "total_models": len(self._models),
            "total_size_mb": round(total_size / (1024 * 1024), 2),
            "models": models_info
        }


class CategoryEmbeddingsCache:
    """
    Cache de embeddings de categorias
    
    Evita recomputar embeddings de categorias a cada inicialização
    """
    
    def __init__(self, cache_path: Path):
        """
        Args:
            cache_path: Caminho do arquivo de cache
        """
        self.cache_path = cache_path
        self.cache_path.parent.mkdir(parents=True, exist_ok=True)
        
        logger.info(f"Category embeddings cache: {cache_path}")
    
    def load(self) -> Optional[Dict]:
        """
        Carrega embeddings do cache
        
        Returns:
            Dict com embeddings ou None se não existe
        """
        if not self.cache_path.exists():
            logger.info("Cache de categorias não encontrado")
            return None
        
        try:
            with open(self.cache_path, 'rb') as f:
                data = pickle.load(f)
            
            logger.info(
                "Cache de categorias carregado",
                extra={
                    "extra_data": {
                        "shopee_count": len(data.get("shopee", [])),
                        "ml_count": len(data.get("ml", []))
                    }
                }
            )
            
            return data
        
        except Exception as e:
            logger.warning(f"Erro ao carregar cache de categorias: {e}")
            return None
    
    def save(self, data: Dict):
        """
        Salva embeddings no cache
        
        Args:
            data: Dict com embeddings de categorias
        """
        try:
            with open(self.cache_path, 'wb') as f:
                pickle.dump(data, f, protocol=pickle.HIGHEST_PROTOCOL)
            
            logger.info(
                "Cache de categorias salvo",
                extra={
                    "extra_data": {
                        "shopee_count": len(data.get("shopee", [])),
                        "ml_count": len(data.get("ml", [])),
                        "file_size_mb": round(self.cache_path.stat().st_size / (1024 * 1024), 2)
                    }
                }
            )
        
        except Exception as e:
            logger.error(f"Erro ao salvar cache de categorias: {e}", exc_info=True)
    
    def invalidate(self):
        """Remove cache"""
        if self.cache_path.exists():
            self.cache_path.unlink()
            logger.info("Cache de categorias invalidado")


# Instância global
model_manager = ModelManager()


def get_model_manager() -> ModelManager:
    """Retorna instância do model manager"""
    return model_manager
