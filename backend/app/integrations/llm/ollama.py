"""Adapter for a model served by Ollama (local, free, runs in its own container).

It translates the application's LlmRequest into Ollama's HTTP format and the
reply back into an LlmResponse. Everything specific to Ollama stays in this file.
"""

import httpx

from app.agents.llm import LlmError, LlmRequest, LlmResponse


class OllamaAdapter:
    name = "ollama"

    def __init__(self, base_url: str, model: str, timeout_seconds: float = 90.0):
        self.model = model
        self._client = httpx.Client(base_url=base_url, timeout=timeout_seconds)

    def generate(self, request: LlmRequest) -> LlmResponse:
        payload = {
            "model": self.model,
            "stream": False,
            "format": request.json_schema,  # asks Ollama to answer with JSON that follows this schema
            "options": {"temperature": request.temperature, "num_predict": 1200},
            "keep_alive": "30m",  # keep the model in memory between turns
            "messages": [
                {"role": "system", "content": request.system},
                {"role": "user", "content": request.prompt},
            ],
        }
        try:
            reply = self._client.post("/api/chat", json=payload)
            reply.raise_for_status()
            text = reply.json()["message"]["content"]
        except httpx.HTTPError as error:
            raise LlmError(f"ollama request failed: {error}") from error
        except (KeyError, TypeError, ValueError) as error:
            raise LlmError(f"ollama sent an unexpected reply: {error}") from error
        if not text.strip():
            raise LlmError("ollama returned an empty answer")
        return LlmResponse(text=text, provider=self.name, model=self.model)
