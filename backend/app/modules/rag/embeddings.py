"""CPU-friendly multilingual embedding provider abstraction (English + Marathi)."""

from functools import lru_cache
import hashlib
import math
import re
from typing import Protocol
import unicodedata

from app.core.config import Settings

# Cross-lingual Marathi <-> English civic domain synonym anchors so a Marathi query
# aligns semantically with English verified documents (and vice versa) even on CPU!
_BILINGUAL_ANCHORS: dict[str, list[str]] = {
    "शिष्यवृत्ती": ["scholarship", "mahadbt", "tuition", "stipend"],
    "विद्यार्थी": ["student", "scholarship", "college", "education"],
    "उत्पन्न": ["income", "annual_income", "certificate", "salary"],
    "दाखला": ["certificate", "document", "proof"],
    "कागदपत्रे": ["document", "documents", "required", "certificate"],
    "पात्रता": ["eligibility", "eligible", "criteria", "rules"],
    "अर्ज": ["apply", "application", "procedure", "process", "portal"],
    "शेतकरी": ["farmer", "agriculture", "krishi", "pmkisan"],
    "अनुदान": ["subsidy", "grant", "assistance", "financial"],
    "सिंचन": ["irrigation", "drip", "sprinkler", "water"],
    "ठिबक": ["drip", "irrigation", "subsidy"],
    "पीक": ["crop", "crops", "pmfby", "insurance"],
    "विमा": ["insurance", "pmfby", "health", "mjpjay"],
    "महिला": ["women", "female", "ladki", "welfare"],
    "आरोग्य": ["health", "hospital", "mjpjay", "pmjay"],
    "घरकुल": ["housing", "pmay", "house", "home"],
    "जात": ["caste", "category", "obc", "sc", "st"],
    "अधिवास": ["domicile", "maharashtra", "resident"],
    "सातबारा": ["7/12", "satbara", "land", "extract"],
    "शेवटची": ["deadline", "last_date", "dates"],
}

_TOKEN_RE = re.compile(r"[\w\u0900-\u097F]+", re.UNICODE)


class EmbeddingProvider(Protocol):
    dimensions: int

    def embed_document(self, text: str) -> list[float]: ...

    def embed_query(self, text: str) -> list[float]: ...


class LocalMultilingualHashEmbedder:
    """Zero-GPU, deterministic 768-dim bilingual (EN + MR) feature-hashing embedder.

    Combines Unicode NFC word tokens, cross-lingual Marathi<->English civic anchors,
    and character 3-4 grams into an L2-normalized vector. Runs in <2 ms on CPU.
    """

    def __init__(self, dimensions: int = 768) -> None:
        self.dimensions = dimensions

    def _embed(self, text: str) -> list[float]:
        normalized = unicodedata.normalize("NFC", text).lower()
        tokens = _TOKEN_RE.findall(normalized)
        vec = [0.0] * self.dimensions

        features: list[tuple[str, float]] = []
        for tok in tokens:
            if len(tok) < 2:
                continue
            features.append((f"w:{tok}", 2.0))
            # Expand Marathi <-> English civic anchors for cross-lingual recall
            for anchor_mr, en_equivalents in _BILINGUAL_ANCHORS.items():
                if anchor_mr in tok:
                    for eq in en_equivalents:
                        features.append((f"w:{eq}", 1.6))
                elif tok in en_equivalents:
                    features.append((f"w:{anchor_mr}", 1.4))
            # Character 3-grams help with Marathi morphological inflections
            if len(tok) >= 4:
                for i in range(len(tok) - 2):
                    features.append((f"c:{tok[i : i + 3]}", 0.5))

        for feat, weight in features:
            digest = hashlib.blake2b(feat.encode("utf-8"), digest_size=8).digest()
            idx = int.from_bytes(digest[:4], "little") % self.dimensions
            sign = 1.0 if (digest[4] & 1) == 0 else -1.0
            vec[idx] += sign * weight

        norm = math.sqrt(sum(v * v for v in vec))
        if norm > 0.0:
            vec = [round(v / norm, 6) for v in vec]
        return vec

    def embed_document(self, text: str) -> list[float]:
        return self._embed(text)

    def embed_query(self, text: str) -> list[float]:
        return self._embed(text)


class SentenceTransformerEmbedder:
    """Optional Hugging Face multilingual-e5-base embedder (requires sentence-transformers)."""

    def __init__(self, model_name: str, dimensions: int = 768) -> None:
        from sentence_transformers import SentenceTransformer  # type: ignore[import-not-found]

        self._model = SentenceTransformer(model_name, device="cpu")
        self.dimensions = dimensions

    def embed_document(self, text: str) -> list[float]:
        return self._model.encode(f"passage: {text}", normalize_embeddings=True).tolist()

    def embed_query(self, text: str) -> list[float]:
        return self._model.encode(f"query: {text}", normalize_embeddings=True).tolist()


@lru_cache
def _cached_embedder(provider: str, model_name: str, dimensions: int) -> EmbeddingProvider:
    if provider == "sentence_transformers":
        return SentenceTransformerEmbedder(model_name=model_name, dimensions=dimensions)
    return LocalMultilingualHashEmbedder(dimensions=dimensions)


def get_embedding_provider(settings: Settings) -> EmbeddingProvider:
    return _cached_embedder(
        settings.embedding_provider,
        settings.embedding_model_name,
        settings.embedding_dimensions,
    )
