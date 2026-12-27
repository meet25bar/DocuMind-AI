"""Local Ollama LLM client (<4B parameter model, zero cloud inference)."""

from __future__ import annotations

import json
import logging
from typing import Iterator

import httpx

from backend.config import (
    LLM_MAX_TOKENS,
    LLM_MODEL,
    LLM_MODEL_PARAMS,
    LLM_MODEL_QUANT,
    LLM_NUM_CTX,
    LLM_TEMPERATURE,
    LLM_TIMEOUT_SECONDS,
    OLLAMA_BASE_URL,
)
from backend.models.schemas import ModelStatus

logger = logging.getLogger(__name__)


class LocalLLMClient:
    """Thin HTTP client for a strictly local Ollama runtime."""

    def __init__(
        self,
        base_url: str = OLLAMA_BASE_URL,
        model: str = LLM_MODEL,
        timeout: int = LLM_TIMEOUT_SECONDS,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout = timeout

    def _is_model_present(self, installed_names: list[str]) -> bool:
        target = self.model.lower()
        target_base = target.split(":")[0]
        for name in installed_names:
            n = name.lower()
            if n == target or (":" not in target and n.startswith(target_base + ":")):
                return True
        return False

    def get_status(self) -> ModelStatus:
        """Check local Ollama health, installed models, and live model memory (/api/ps)."""
        try:
            with httpx.Client(timeout=4.0) as client:
                tags_resp = client.get(f"{self.base_url}/api/tags")
                tags_resp.raise_for_status()
                tags_data = tags_resp.json()
                installed = [m.get("name", "") for m in tags_data.get("models", [])]

                mem_mb: float | None = None
                vram_mb: float | None = None
                try:
                    ps_resp = client.get(f"{self.base_url}/api/ps")
                    if ps_resp.status_code == 200:
                        for m in ps_resp.json().get("models", []):
                            if self.model.lower().split(":")[0] in m.get("name", "").lower():
                                if m.get("size"):
                                    mem_mb = round(m["size"] / (1024 * 1024), 1)
                                if m.get("size_vram"):
                                    vram_mb = round(m["size_vram"] / (1024 * 1024), 1)
                except Exception:
                    pass

            if not self._is_model_present(installed):
                return ModelStatus(
                    name=self.model,
                    parameters=LLM_MODEL_PARAMS,
                    quantization=LLM_MODEL_QUANT,
                    status="unavailable",
                    memory_mb=mem_mb,
                    vram_mb=vram_mb,
                    available_models=installed,
                    error=f"Model '{self.model}' is not pulled in Ollama. Run: ollama pull {self.model}",
                )

            return ModelStatus(
                name=self.model,
                parameters=LLM_MODEL_PARAMS,
                quantization=LLM_MODEL_QUANT,
                status="ready",
                memory_mb=mem_mb,
                vram_mb=vram_mb,
                available_models=installed,
                error=None,
            )
        except Exception as exc:
            return ModelStatus(
                name=self.model,
                parameters=LLM_MODEL_PARAMS,
                quantization=LLM_MODEL_QUANT,
                status="unavailable",
                available_models=[],
                error=f"Local Ollama runtime unreachable at {self.base_url}: {exc}",
            )

    def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = LLM_TEMPERATURE,
        max_tokens: int = LLM_MAX_TOKENS,
    ) -> str:
        """Generate a complete grounded response synchronously from local Ollama."""
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "stream": False,
            "options": {
                "temperature": temperature,
                "num_ctx": LLM_NUM_CTX,
                "num_predict": max_tokens,
            },
        }
        try:
            with httpx.Client(timeout=self.timeout) as client:
                resp = client.post(f"{self.base_url}/api/chat", json=payload)
                resp.raise_for_status()
                data = resp.json()
                return (data.get("message") or {}).get("content", "").strip()
        except httpx.HTTPError as exc:
            logger.error("Local Ollama generation error: %s", exc)
            raise RuntimeError(f"Local LLM inference failed: {exc}") from exc

    def stream_generate(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = LLM_TEMPERATURE,
        max_tokens: int = LLM_MAX_TOKENS,
    ) -> Iterator[str]:
        """Yield tokens incrementally from local Ollama."""
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "stream": True,
            "options": {
                "temperature": temperature,
                "num_ctx": LLM_NUM_CTX,
                "num_predict": max_tokens,
            },
        }
        try:
            with httpx.Client(timeout=self.timeout) as client:
                with client.stream("POST", f"{self.base_url}/api/chat", json=payload) as resp:
                    resp.raise_for_status()
                    for line in resp.iter_lines():
                        if not line:
                            continue
                        chunk = json.loads(line)
                        token = (chunk.get("message") or {}).get("content", "")
                        if token:
                            yield token
                        if chunk.get("done"):
                            break
        except httpx.HTTPError as exc:
            logger.error("Local Ollama streaming error: %s", exc)
            raise RuntimeError(f"Local LLM streaming failed: {exc}") from exc


_client: LocalLLMClient | None = None


def get_llm_client() -> LocalLLMClient:
    global _client
    if _client is None:
        _client = LocalLLMClient()
    return _client
