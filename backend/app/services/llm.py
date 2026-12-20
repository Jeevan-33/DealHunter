"""Optional local LLM through Ollama. Every caller has a deterministic fallback."""
import json
import logging
import time

import httpx
from langchain_ollama import ChatOllama

from ..config import Settings

log = logging.getLogger(__name__)


class LLMService:
    def __init__(self, settings: Settings):
        self.settings = settings
        self._checked_at = 0.0
        self._available = False

    def available(self) -> bool:
        s = self.settings
        if not s.llm_enabled:
            return False
        if time.monotonic() - self._checked_at < 30 and self._checked_at:
            return self._available
        try:
            response = httpx.get(f"{s.ollama_base_url}/api/tags", timeout=1.5)
            names = [m["name"] for m in response.json().get("models", [])]
            self._available = any(n == s.ollama_model or n.split(":")[0] == s.ollama_model for n in names)
        except (httpx.HTTPError, ValueError, KeyError):
            self._available = False
        self._checked_at = time.monotonic()
        return self._available

    def json(self, system: str, user: str) -> dict | None:
        """Return a parsed JSON object, or None on any failure."""
        if not self.available():
            return None
        s = self.settings
        try:
            model = ChatOllama(
                model=s.ollama_model, base_url=s.ollama_base_url, temperature=0, format="json",
                num_predict=320, client_kwargs={"timeout": s.llm_timeout_seconds},
            )
            reply = model.invoke([("system", system), ("human", user)])
            data = json.loads(reply.content)
            return data if isinstance(data, dict) else None
        except Exception as exc:  # any model/transport error means "use the fallback"
            log.warning("LLM call failed: %s", type(exc).__name__)
            return None

    def vision_available(self) -> bool:
        s = self.settings
        if not s.llm_enabled:
            return False
        try:
            response = httpx.get(f"{s.ollama_base_url}/api/tags", timeout=1.5)
            return s.ollama_vision_model in [m["name"] for m in response.json().get("models", [])]
        except (httpx.HTTPError, ValueError, KeyError):
            return False

    def identify_product(self, image_base64: str) -> str | None:
        """Describe the photographed product as a shop search query, using a local model."""
        s = self.settings
        prompt = (
            "Identify the main product in this photo so it can be searched in an online shop. "
            "Include brand and model only if they are clearly visible; never guess them. "
            'Reply with JSON only: {"query": "short search phrase, at most 10 words"}'
        )
        try:
            response = httpx.post(f"{s.ollama_base_url}/api/generate", timeout=s.vision_timeout_seconds, json={
                "model": s.ollama_vision_model, "prompt": prompt, "images": [image_base64],
                "format": "json", "stream": False, "options": {"temperature": 0, "num_predict": 100},
            })
            response.raise_for_status()
            query = json.loads(response.json()["response"]).get("query")
        except Exception as exc:
            log.warning("Vision call failed: %s", type(exc).__name__)
            return None
        return query.strip()[:200] if isinstance(query, str) and query.strip() else None
