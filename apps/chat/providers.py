"""Adaptateurs IA découplés (Gemini API + MockProvider déterministe)."""

from __future__ import annotations

import hashlib
import logging
import math
import re
import unicodedata
from collections.abc import Iterator
from dataclasses import dataclass
from decimal import Decimal
from typing import NoReturn, Protocol

from django.conf import settings
from rest_framework.exceptions import APIException

logger = logging.getLogger(__name__)


class AIProviderError(APIException):
    """Erreur 502 sûre lorsque le fournisseur LLM/Embeddings répond en erreur."""

    status_code = 502
    default_detail = (
        "Le service de conseiller IA est momentanément indisponible. "
        "Réessaie dans quelques instants."
    )
    default_code = "ai_provider_error"


_API_KEY_SECRET_RE = re.compile(r"AIza[0-9A-Za-z_-]+")


def _raise_gemini_provider_error(operation: str, model: str, exc: Exception) -> NoReturn:
    raw_msg = str(getattr(exc, "message", "") or "")
    safe_msg = _API_KEY_SECRET_RE.sub("[redacted]", raw_msg).strip()[:200]
    logger.warning(
        "Gemini API error operation=%s model=%s status_code=%s status=%s message=%s",
        operation,
        model,
        getattr(exc, "code", None),
        getattr(exc, "status", None),
        safe_msg,
    )
    raise AIProviderError() from None

_STOPWORDS = frozenset(
    {
        "acceder",
        "apres",
        "au",
        "aux",
        "avec",
        "avoir",
        "ce",
        "ces",
        "combien",
        "comment",
        "dans",
        "de",
        "des",
        "donne",
        "du",
        "elle",
        "en",
        "est",
        "et",
        "exercer",
        "faire",
        "faut",
        "il",
        "je",
        "la",
        "le",
        "les",
        "leur",
        "lui",
        "ma",
        "mais",
        "maitriser",
        "me",
        "mes",
        "mon",
        "ne",
        "nos",
        "notre",
        "nous",
        "on",
        "ou",
        "par",
        "pas",
        "permettent",
        "peut",
        "pour",
        "presente",
        "propose",
        "qu",
        "quand",
        "que",
        "quel",
        "quelle",
        "quelles",
        "quels",
        "qui",
        "quoi",
        "sa",
        "se",
        "ses",
        "situe",
        "son",
        "sont",
        "sur",
        "ta",
        "te",
        "tes",
        "ton",
        "tu",
        "un",
        "une",
        "vos",
        "votre",
        "vous",
        "y",
    }
)


@dataclass(frozen=True)
class LLMResponse:
    text: str
    tokens_in: int = 0
    tokens_out: int = 0
    estimated_cost_usd: Decimal = Decimal("0.000000")


class AIProvider(Protocol):
    def embed(self, text: str, *, task_type: str = "RETRIEVAL_QUERY") -> list[float]: ...

    def generate(self, *, system_prompt: str, user_prompt: str) -> LLMResponse: ...

    def generate_stream(self, *, system_prompt: str, user_prompt: str) -> Iterator[str]: ...


def _tokenize_fr(text: str) -> list[str]:
    decomposed = unicodedata.normalize("NFKD", text.lower())
    ascii_text = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    raw_tokens = re.findall(r"[a-z0-9]{2,}", ascii_text)
    tokens: list[str] = []
    for tok in raw_tokens:
        if tok in _STOPWORDS:
            continue
        if len(tok) > 4 and tok.endswith("s"):
            tok = tok[:-1]
        tokens.append(tok)
    return tokens


def _hash_feature(feature: str, dim: int) -> tuple[int, float]:
    digest = hashlib.blake2b(feature.encode("utf-8"), digest_size=8).digest()
    raw_int = int.from_bytes(digest, "big")
    idx = raw_int % dim
    sign = 1.0 if ((raw_int >> 1) & 1) == 0 else -1.0
    return idx, sign


class MockAIProvider:
    """Fournisseur déterministe sans réseau pour tests unitaires et éval offline."""

    def __init__(self, dim: int = 768) -> None:
        self.dim = dim

    def embed(self, text: str, *, task_type: str = "RETRIEVAL_QUERY") -> list[float]:
        vec = [0.0] * self.dim
        tokens = _tokenize_fr(text)
        if not tokens:
            vec[0] = 1.0
            return vec

        for tok in tokens:
            idx, sign = _hash_feature(f"u:{tok}", self.dim)
            vec[idx] += sign
        for a, b in zip(tokens, tokens[1:], strict=False):
            idx, sign = _hash_feature(f"b:{a}_{b}", self.dim)
            vec[idx] += 1.2 * sign

        norm = math.sqrt(sum(v * v for v in vec))
        if norm == 0.0:
            vec[0] = 1.0
            return vec
        return [v / norm for v in vec]

    def generate(self, *, system_prompt: str, user_prompt: str) -> LLMResponse:
        sources_block = ""
        m = re.search(r"<SOURCES_VERIFIEES>\n(.*?)\n</SOURCES_VERIFIEES>", user_prompt, re.S)
        if m:
            sources_block = m.group(1).strip()

        if not sources_block:
            return LLMResponse(
                text=(
                    "Je ne dispose pas d'information vérifiée suffisante dans ma base "
                    "pour répondre avec certitude."
                ),
                tokens_in=max(len(user_prompt) // 4, 1),
                tokens_out=20,
            )

        first_entry = sources_block.split("\n---\n")[0].strip()
        lines = [line.strip() for line in first_entry.splitlines() if line.strip()]
        header = lines[0] if lines else "Source vérifiée"
        body_lines = [line for line in lines[1:4] if line]
        summary = " ".join(body_lines)
        answer = (
            f"D'après la base vérifiée TchadElan : {summary} "
            f"[{header}]. Cette orientation reste indicative ; "
            "le choix final t'appartient avec ta famille."
        )
        return LLMResponse(
            text=answer,
            tokens_in=max((len(system_prompt) + len(user_prompt)) // 4, 1),
            tokens_out=max(len(answer) // 4, 1),
            estimated_cost_usd=Decimal("0.000000"),
        )

    def generate_stream(self, *, system_prompt: str, user_prompt: str) -> Iterator[str]:
        resp = self.generate(system_prompt=system_prompt, user_prompt=user_prompt)
        words = resp.text.split(" ")
        for idx, word in enumerate(words):
            yield word if idx == len(words) - 1 else f"{word} "


class GeminiAIProvider:
    """Adaptateur Google Gemini API (AI Studio gratuit / Pay-as-you-go)."""

    def __init__(
        self,
        *,
        api_key: str,
        chat_model: str,
        embedding_model: str,
        dim: int = 768,
    ) -> None:
        cleaned_key = api_key.strip().strip('"').strip("'")
        if not cleaned_key:
            raise ValueError("GEMINI_API_KEY est requis pour utiliser GeminiAIProvider.")
        from google import genai

        self._client = genai.Client(api_key=cleaned_key)
        self._chat_model = chat_model
        self._embedding_model = embedding_model
        self._dim = dim

    def embed(self, text: str, *, task_type: str = "RETRIEVAL_QUERY") -> list[float]:
        from google.genai import errors, types

        try:
            res = self._client.models.embed_content(
                model=self._embedding_model,
                contents=text,
                config=types.EmbedContentConfig(
                    task_type=task_type,
                    output_dimensionality=self._dim,
                ),
            )
        except errors.APIError as exc:
            _raise_gemini_provider_error("embed_content", self._embedding_model, exc)
        return list(res.embeddings[0].values)

    def generate(self, *, system_prompt: str, user_prompt: str) -> LLMResponse:
        from google.genai import errors, types

        try:
            res = self._client.models.generate_content(
                model=self._chat_model,
                contents=user_prompt,
                config=types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    temperature=0.1,
                    max_output_tokens=600,
                ),
            )
        except errors.APIError as exc:
            _raise_gemini_provider_error("generate_content", self._chat_model, exc)
        usage = getattr(res, "usage_metadata", None)
        tokens_in = int(getattr(usage, "prompt_token_count", 0) or 0)
        tokens_out = int(getattr(usage, "candidates_token_count", 0) or 0)
        # Estimation indicative Flash (~$0.075/1M in, ~$0.30/1M out ; $0 en free tier)
        est_cost = Decimal(str(round((tokens_in * 0.000000075) + (tokens_out * 0.0000003), 6)))
        return LLMResponse(
            text=(res.text or "").strip(),
            tokens_in=tokens_in,
            tokens_out=tokens_out,
            estimated_cost_usd=est_cost,
        )

    def generate_stream(self, *, system_prompt: str, user_prompt: str) -> Iterator[str]:
        from google.genai import errors, types

        try:
            stream = self._client.models.generate_content_stream(
                model=self._chat_model,
                contents=user_prompt,
                config=types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    temperature=0.1,
                    max_output_tokens=600,
                ),
            )
            for chunk in stream:
                if getattr(chunk, "text", None):
                    yield chunk.text
        except errors.APIError as exc:
            _raise_gemini_provider_error("generate_content_stream", self._chat_model, exc)


def get_ai_provider() -> AIProvider:
    """Instancie le fournisseur IA configuré (mock par défaut hors API key)."""
    provider_name = getattr(settings, "LLM_PROVIDER", "mock").lower()
    dim = int(getattr(settings, "RAG_EMBEDDING_DIM", 768))
    if provider_name == "gemini" and getattr(settings, "GEMINI_API_KEY", ""):
        return GeminiAIProvider(
            api_key=settings.GEMINI_API_KEY,
            chat_model=getattr(settings, "GEMINI_CHAT_MODEL", "gemini-3.5-flash-lite"),
            embedding_model=getattr(settings, "GEMINI_EMBEDDING_MODEL", "gemini-embedding-001"),
            dim=dim,
        )
    return MockAIProvider(dim=dim)
