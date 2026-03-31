"""
Schema Unificado de Produto - Suporta dados heterogêneos de múltiplos fornecedores

Design Principles:
- Campos core obrigatórios (titulo, preco, fornecedor)
- Campos opcionais normalizados (dimensoes, peso, codigos)
- Atributos extras em JSON flexível
- Suporte a múltiplas imagens
- Embeddings pré-computados para performance
"""

from dataclasses import dataclass, field, asdict
from typing import Optional, List, Dict, Any
from datetime import datetime
from decimal import Decimal
import json


@dataclass
class DimensoesProduto:
    """Dimensões normalizadas em centímetros"""
    altura_cm: Optional[float] = None
    largura_cm: Optional[float] = None
    comprimento_cm: Optional[float] = None
    peso_kg: Optional[float] = None
    
    # Dimensões de embalagem (quando disponível)
    altura_caixa_cm: Optional[float] = None
    largura_caixa_cm: Optional[float] = None
    comprimento_caixa_cm: Optional[float] = None
    peso_caixa_kg: Optional[float] = None
    cubagem_m3: Optional[float] = None
    
    def calcular_cubagem(self) -> Optional[float]:
        """Calcula cubagem em m³"""
        if all([self.altura_cm, self.largura_cm, self.comprimento_cm]):
            return (self.altura_cm * self.largura_cm * self.comprimento_cm) / 1_000_000
        return None
    
    def to_dict(self) -> Dict[str, Any]:
        return {k: v for k, v in asdict(self).items() if v is not None}


@dataclass
class CodigosProduto:
    """Códigos de identificação do produto"""
    sku_fornecedor: Optional[str] = None
    ean13: Optional[str] = None
    codigo_barras: Optional[str] = None
    ncm: Optional[str] = None
    mpn: Optional[str] = None  # Manufacturer Part Number
    referencia: Optional[str] = None
    codigo_interno: Optional[str] = None
    inmetro: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {k: v for k, v in asdict(self).items() if v is not None}


@dataclass
class PrecoProduto:
    """Estrutura de preços"""
    valor_unitario: float
    valor_caixa: Optional[float] = None
    valor_promocional: Optional[float] = None
    qtd_minima: int = 1
    qtd_caixa_master: Optional[int] = None
    moeda: str = "BRL"
    
    def preco_efetivo(self) -> float:
        """Retorna preço efetivo (promocional se disponível)"""
        return self.valor_promocional if self.valor_promocional else self.valor_unitario
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class ImagensProduto:
    """URLs de imagens do produto"""
    imagem_principal: Optional[str] = None
    imagens_adicionais: List[str] = field(default_factory=list)
    
    def todas_imagens(self) -> List[str]:
        """Retorna lista com todas as imagens"""
        imgs = []
        if self.imagem_principal:
            imgs.append(self.imagem_principal)
        imgs.extend(self.imagens_adicionais)
        return imgs
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "imagem_principal": self.imagem_principal,
            "imagens_adicionais": self.imagens_adicionais
        }


@dataclass
class CategorizacaoML:
    """Categorização automática via ML"""
    # Shopee
    categoria_shopee: Optional[str] = None
    categoria_shopee_id: Optional[str] = None
    subcategoria_shopee: Optional[str] = None
    subcategoria_shopee_id: Optional[str] = None
    score_shopee: Optional[float] = None  # 0-100
    
    # Mercado Livre
    categoria_ml: Optional[str] = None
    categoria_ml_id: Optional[str] = None
    subcategoria_ml: Optional[str] = None
    subcategoria_ml_id: Optional[str] = None
    score_ml: Optional[float] = None  # 0-100
    
    # Metadados
    metodo_categorizacao: Optional[str] = None  # "sentence_transformer", "clip", "hybrid"
    data_categorizacao: Optional[datetime] = None
    requer_revisao: bool = False  # True se score < 70
    
    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        if self.data_categorizacao:
            d['data_categorizacao'] = self.data_categorizacao.isoformat()
        return {k: v for k, v in d.items() if v is not None}


@dataclass
class EmbeddingsProduto:
    """Embeddings pré-computados para busca rápida"""
    embedding_texto: Optional[List[float]] = None  # Sentence Transformer (384 dim)
    embedding_imagem: Optional[List[float]] = None  # CLIP (512 dim)
    embedding_mypuf: Optional[str] = None  # MyPUF hash
    
    modelo_texto: str = "paraphrase-multilingual-mpnet-base-v2"
    modelo_imagem: str = "openai/clip-vit-base-patch32"
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "embedding_texto": self.embedding_texto,
            "embedding_imagem": self.embedding_imagem,
            "embedding_mypuf": self.embedding_mypuf,
            "modelo_texto": self.modelo_texto,
            "modelo_imagem": self.modelo_imagem
        }


@dataclass
class ProdutoUnificado:
    """
    Produto Unificado - Schema flexível para múltiplos fornecedores
    
    Suporta dados heterogêneos mantendo campos core padronizados
    e permitindo extensões via atributos_extras
    """
    
    # ===== CAMPOS CORE (OBRIGATÓRIOS) =====
    id_interno: str  # UUID gerado
    fornecedor: str  # "Emilar", "Clink", "Zeinimport", etc.
    titulo: str
    preco: PrecoProduto
    
    # ===== CAMPOS ESTRUTURADOS (OPCIONAIS) =====
    codigos: CodigosProduto = field(default_factory=CodigosProduto)
    dimensoes: DimensoesProduto = field(default_factory=DimensoesProduto)
    imagens: ImagensProduto = field(default_factory=ImagensProduto)
    categorizacao: CategorizacaoML = field(default_factory=CategorizacaoML)
    embeddings: EmbeddingsProduto = field(default_factory=EmbeddingsProduto)
    
    # ===== ATRIBUTOS DO PRODUTO =====
    descricao: Optional[str] = None
    marca: Optional[str] = None
    cor: Optional[str] = None
    material: Optional[str] = None
    tamanho: Optional[str] = None
    composicao: Optional[str] = None
    
    # ===== METADADOS =====
    url_produto: Optional[str] = None
    categoria_fornecedor: Optional[str] = None
    subcategoria_fornecedor: Optional[str] = None
    estoque_disponivel: Optional[int] = None
    
    # ===== ATRIBUTOS EXTRAS (JSON FLEXÍVEL) =====
    # Campos específicos de cada fornecedor que não se encaixam no schema
    atributos_extras: Dict[str, Any] = field(default_factory=dict)
    
    # ===== CONTROLE =====
    data_criacao: datetime = field(default_factory=datetime.now)
    data_atualizacao: datetime = field(default_factory=datetime.now)
    versao_schema: str = "1.0"
    
    def to_dict(self) -> Dict[str, Any]:
        """Serializa para dicionário (compatível com JSON/SQLite)"""
        return {
            "id_interno": self.id_interno,
            "fornecedor": self.fornecedor,
            "titulo": self.titulo,
            "preco": self.preco.to_dict(),
            "codigos": self.codigos.to_dict(),
            "dimensoes": self.dimensoes.to_dict(),
            "imagens": self.imagens.to_dict(),
            "categorizacao": self.categorizacao.to_dict(),
            "embeddings": self.embeddings.to_dict(),
            "descricao": self.descricao,
            "marca": self.marca,
            "cor": self.cor,
            "material": self.material,
            "tamanho": self.tamanho,
            "composicao": self.composicao,
            "url_produto": self.url_produto,
            "categoria_fornecedor": self.categoria_fornecedor,
            "subcategoria_fornecedor": self.subcategoria_fornecedor,
            "estoque_disponivel": self.estoque_disponivel,
            "atributos_extras": self.atributos_extras,
            "data_criacao": self.data_criacao.isoformat(),
            "data_atualizacao": self.data_atualizacao.isoformat(),
            "versao_schema": self.versao_schema
        }
    
    def to_json(self) -> str:
        """Serializa para JSON"""
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=2)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ProdutoUnificado':
        """Deserializa de dicionário"""
        # Reconstrói objetos nested
        preco = PrecoProduto(**data.get("preco", {}))
        codigos = CodigosProduto(**data.get("codigos", {}))
        dimensoes = DimensoesProduto(**data.get("dimensoes", {}))
        imagens = ImagensProduto(**data.get("imagens", {}))
        categorizacao = CategorizacaoML(**data.get("categorizacao", {}))
        embeddings = EmbeddingsProduto(**data.get("embeddings", {}))
        
        # Converte datas
        data_criacao = datetime.fromisoformat(data.get("data_criacao", datetime.now().isoformat()))
        data_atualizacao = datetime.fromisoformat(data.get("data_atualizacao", datetime.now().isoformat()))
        
        return cls(
            id_interno=data["id_interno"],
            fornecedor=data["fornecedor"],
            titulo=data["titulo"],
            preco=preco,
            codigos=codigos,
            dimensoes=dimensoes,
            imagens=imagens,
            categorizacao=categorizacao,
            embeddings=embeddings,
            descricao=data.get("descricao"),
            marca=data.get("marca"),
            cor=data.get("cor"),
            material=data.get("material"),
            tamanho=data.get("tamanho"),
            composicao=data.get("composicao"),
            url_produto=data.get("url_produto"),
            categoria_fornecedor=data.get("categoria_fornecedor"),
            subcategoria_fornecedor=data.get("subcategoria_fornecedor"),
            estoque_disponivel=data.get("estoque_disponivel"),
            atributos_extras=data.get("atributos_extras", {}),
            data_criacao=data_criacao,
            data_atualizacao=data_atualizacao,
            versao_schema=data.get("versao_schema", "1.0")
        )
    
    def texto_para_embedding(self) -> str:
        """Gera texto concatenado para embedding (Sentence Transformer)"""
        partes = [self.titulo]
        
        if self.descricao:
            partes.append(self.descricao)
        if self.marca:
            partes.append(f"Marca: {self.marca}")
        if self.cor:
            partes.append(f"Cor: {self.cor}")
        if self.material:
            partes.append(f"Material: {self.material}")
        if self.categoria_fornecedor:
            partes.append(f"Categoria: {self.categoria_fornecedor}")
        
        return " | ".join(partes)
    
    def atualizar_timestamp(self):
        """Atualiza timestamp de modificação"""
        self.data_atualizacao = datetime.now()
