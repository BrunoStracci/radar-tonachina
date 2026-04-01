import asyncio
import re
import threading
import unicodedata
from typing import Any, Dict, Optional, Tuple

import numpy as np


class MotorHibrido:
    MODELO_CLIP = "openai/clip-vit-base-patch32"
    TAMANHO_IMAGEM = (224, 224)
    TIMEOUT_DOWNLOAD_SEGUNDOS = 7
    PESO_TEXTO = 0.40
    PESO_IMAGEM = 0.60
    PENALIDADE_VETO = 50.0

    _PADRAO_VOLTAGEM = re.compile(r"\b(110|127|220)\s*v\b|\bbivolt\b", re.IGNORECASE)
    _PADRAO_QTD = re.compile(
        r"\b(?:(\d+)\s*)?(kit|kits|pct|pcts|pacote|pacotes|cx|caixa|caixas|jogo|jogos|unidade|unidades|unit|units?)\b",
        re.IGNORECASE,
    )

    def __init__(self) -> None:
        self._clip_model = None
        self._clip_processor = None
        self._clip_device = None
        self._clip_disponivel = None
        self._model_lock = threading.Lock()
        self._embedding_cache: Dict[str, np.ndarray] = {}
        self.ultimo_score_texto: Optional[float] = None
        self.ultimo_score_visual: Optional[float] = None
        self.ultimo_veto_tecnico: bool = False

    def _normalizar_texto(self, texto: Optional[str]) -> str:
        if not texto:
            return ""
        texto = unicodedata.normalize("NFKD", texto)
        texto = "".join(ch for ch in texto if not unicodedata.combining(ch))
        texto = texto.lower()
        texto = re.sub(r"\s+", " ", texto)
        texto = re.sub(r"\s*([/\\-])\s*", r"\1", texto)
        texto = re.sub(r"(\d)\s*v\b", r"\1v", texto)
        return texto.strip()

    def _extrair_voltagens(self, texto_normalizado: str) -> set:
        if not texto_normalizado:
            return set()
        if "bivolt" in texto_normalizado:
            return {"bivolt"}
        voltagens = set()
        for match in self._PADRAO_VOLTAGEM.finditer(texto_normalizado):
            valor = match.group(1)
            if valor:
                voltagens.add(valor)
        if len(voltagens) >= 2:
            return {"bivolt"}
        return voltagens

    def _extrair_kit_quantidade(self, texto_normalizado: str) -> Tuple[Optional[str], Optional[int]]:
        if not texto_normalizado:
            return None, None
        match = self._PADRAO_QTD.search(texto_normalizado)
        if not match:
            return None, None
        quantidade = int(match.group(1)) if match.group(1) else None
        token = match.group(2).lower()
        if token in {"kit", "kits", "jogo", "jogos", "conjunto", "conjuntos"}:
            return "kit", quantidade
        if token in {"pct", "pcts", "pacote", "pacotes", "cx", "caixa", "caixas"}:
            return "pack", quantidade
        if token in {"unidade", "unidades", "unit", "units"}:
            return "unit", quantidade
        return "outro", quantidade

    def _verificar_veto_tecnico(self, texto1: Optional[str], texto2: Optional[str]) -> bool:
        texto1_norm = self._normalizar_texto(texto1)
        texto2_norm = self._normalizar_texto(texto2)

        voltagens1 = self._extrair_voltagens(texto1_norm)
        voltagens2 = self._extrair_voltagens(texto2_norm)
        if voltagens1 and voltagens2:
            if "bivolt" not in voltagens1 and "bivolt" not in voltagens2 and voltagens1 != voltagens2:
                return True

        tipo1, qtd1 = self._extrair_kit_quantidade(texto1_norm)
        tipo2, qtd2 = self._extrair_kit_quantidade(texto2_norm)
        if tipo1 and tipo2:
            if tipo1 != tipo2:
                return True
            if qtd1 is not None and qtd2 is not None and qtd1 != qtd2:
                return True

        return False

    def _carregar_clip_se_necessario(self) -> bool:
        if self._clip_disponivel is False:
            return False
        if self._clip_model is not None and self._clip_processor is not None:
            return True

        with self._model_lock:
            if self._clip_model is not None and self._clip_processor is not None:
                return True
            try:
                import torch
                from transformers import CLIPModel, CLIPProcessor

                self._clip_device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
                self._clip_model = CLIPModel.from_pretrained(self.MODELO_CLIP).to(self._clip_device)
                self._clip_model.eval()
                self._clip_processor = CLIPProcessor.from_pretrained(self.MODELO_CLIP)
                self._clip_disponivel = True
                return True
            except Exception:
                self._clip_model = None
                self._clip_processor = None
                self._clip_device = None
                self._clip_disponivel = False
                return False

    async def _baixar_imagem(self, session: Any, url: Optional[str]) -> Optional[Any]:
        if not url or not isinstance(url, str):
            return None
        url = url.strip()
        if not url:
            return None
        try:
            async with session.get(url) as response:
                if response.status != 200:
                    return None
                conteudo = await response.read()
        except Exception:
            return None

        try:
            from io import BytesIO
            from PIL import Image

            imagem = Image.open(BytesIO(conteudo)).convert("RGB")
            imagem = imagem.resize(self.TAMANHO_IMAGEM)
            return imagem
        except Exception:
            return None

    def _gerar_embedding_imagem_sync(self, imagem: Any) -> Optional[np.ndarray]:
        if imagem is None:
            return None
        if not self._carregar_clip_se_necessario():
            return None

        try:
            import torch

            inputs = self._clip_processor(images=imagem, return_tensors="pt")
            if self._clip_device is not None:
                inputs = {k: v.to(self._clip_device) if hasattr(v, "to") else v for k, v in inputs.items()}
            with torch.no_grad():
                features = self._clip_model.get_image_features(**inputs)
            embedding = features[0].detach().cpu().numpy()
            return embedding
        except Exception:
            return None

    async def _obter_embedding_por_url(self, session: Any, url: Optional[str]) -> Optional[np.ndarray]:
        if not url or not isinstance(url, str):
            return None
        url_limpa = url.strip()
        if not url_limpa:
            return None
        if url_limpa in self._embedding_cache:
            return self._embedding_cache[url_limpa]

        imagem = await self._baixar_imagem(session, url_limpa)
        if imagem is None:
            return None

        embedding = await asyncio.to_thread(self._gerar_embedding_imagem_sync, imagem)
        if embedding is None:
            return None

        self._embedding_cache[url_limpa] = embedding
        return embedding

    def _score_textual(self, texto1: Optional[str], texto2: Optional[str]) -> float:
        try:
            from rapidfuzz import fuzz
        except Exception:
            return 0.0

        t1 = self._normalizar_texto(texto1)
        t2 = self._normalizar_texto(texto2)
        if not t1 or not t2:
            return 0.0
        return float(fuzz.token_set_ratio(t1, t2))

    def _score_visual(self, emb1: np.ndarray, emb2: np.ndarray) -> float:
        if emb1 is None or emb2 is None:
            return 0.0
        norma1 = float(np.linalg.norm(emb1))
        norma2 = float(np.linalg.norm(emb2))
        if norma1 == 0.0 or norma2 == 0.0:
            return 0.0
        similaridade = float(np.dot(emb1, emb2) / (norma1 * norma2))
        return similaridade * 100.0

    async def calcular_score_final(
        self,
        texto_fornecedor: Optional[str],
        img_fornecedor: Optional[str],
        texto_anuncio: Optional[str],
        img_anuncio: Optional[str],
    ) -> float:
        score_texto = self._score_textual(texto_fornecedor, texto_anuncio)
        score_final = score_texto
        self.ultimo_score_texto = score_texto
        self.ultimo_score_visual = None
        self.ultimo_veto_tecnico = False

        imagens_validas = bool(img_fornecedor and img_anuncio)
        if imagens_validas:
            try:
                import aiohttp

                timeout = aiohttp.ClientTimeout(total=self.TIMEOUT_DOWNLOAD_SEGUNDOS)
                async with aiohttp.ClientSession(timeout=timeout) as session:
                    emb_fornecedor, emb_anuncio = await asyncio.gather(
                        self._obter_embedding_por_url(session, img_fornecedor),
                        self._obter_embedding_por_url(session, img_anuncio),
                    )
                if emb_fornecedor is not None and emb_anuncio is not None:
                    score_imagem = self._score_visual(emb_fornecedor, emb_anuncio)
                    self.ultimo_score_visual = score_imagem
                    score_final = (score_texto * self.PESO_TEXTO) + (score_imagem * self.PESO_IMAGEM)
            except Exception:
                score_final = score_texto

        if self._verificar_veto_tecnico(texto_fornecedor, texto_anuncio):
            self.ultimo_veto_tecnico = True
            score_final -= self.PENALIDADE_VETO

        score_final = max(0.0, min(100.0, float(score_final)))
        return score_final
