"""Model providers and the response cache.

Every call goes through `CachedProvider`, keyed by a hash of (provider, model,
prompt, params). A run against a live model fills the cache; CI then replays
the same cache with `ReplayProvider`, so the gate is deterministic and free.
"""
from __future__ import annotations

import hashlib
import json
import os
import time
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class Completion:
    text: str
    latency_ms: float
    prompt_tokens: int = 0
    completion_tokens: int = 0
    cached: bool = False
    meta: dict = field(default_factory=dict)


class ProviderError(RuntimeError):
    pass


class Provider:
    name = "base"

    def __init__(self, model: str, temperature: float = 0.0, max_tokens: int = 512, seed: int = 7):
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.seed = seed

    def params(self) -> dict:
        return {"temperature": self.temperature, "max_tokens": self.max_tokens, "seed": self.seed}

    def complete(self, prompt: str, system: str | None = None, json_mode: bool = False) -> Completion:
        raise NotImplementedError


def _post_json(url: str, payload: dict, headers: dict | None = None, timeout: int = 300) -> dict:
    data = json.dumps(payload).encode()
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json", **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode())
    except Exception as exc:
        raise ProviderError(f"request to {url} failed: {exc}") from exc


class OllamaProvider(Provider):
    """Local models through Ollama's /api/chat endpoint (free, offline)."""

    name = "ollama"

    def __init__(self, model: str, base_url: str | None = None, **kw):
        super().__init__(model, **kw)
        self.base_url = (base_url or os.environ.get("OLLAMA_HOST", "http://localhost:11434")).rstrip("/")

    def complete(self, prompt, system=None, json_mode=False):
        messages = ([{"role": "system", "content": system}] if system else []) + [{"role": "user", "content": prompt}]
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "options": {"temperature": self.temperature, "num_predict": self.max_tokens, "seed": self.seed},
        }
        if json_mode:
            payload["format"] = "json"
        start = time.perf_counter()
        out = _post_json(f"{self.base_url}/api/chat", payload)
        latency = (time.perf_counter() - start) * 1000
        return Completion(
            text=out.get("message", {}).get("content", ""),
            latency_ms=latency,
            prompt_tokens=int(out.get("prompt_eval_count", 0) or 0),
            completion_tokens=int(out.get("eval_count", 0) or 0),
        )


class OpenAICompatProvider(Provider):
    """Any OpenAI-compatible chat endpoint (OpenAI, Groq, vLLM, LM Studio...)."""

    name = "openai"

    def __init__(self, model: str, base_url: str | None = None, api_key_env: str = "OPENAI_API_KEY", **kw):
        super().__init__(model, **kw)
        self.base_url = (base_url or "https://api.openai.com/v1").rstrip("/")
        self.api_key = os.environ.get(api_key_env, "")

    def complete(self, prompt, system=None, json_mode=False):
        messages = ([{"role": "system", "content": system}] if system else []) + [{"role": "user", "content": prompt}]
        payload = {"model": self.model, "messages": messages, "temperature": self.temperature,
                   "max_tokens": self.max_tokens, "seed": self.seed}
        if json_mode:
            payload["response_format"] = {"type": "json_object"}
        start = time.perf_counter()
        out = _post_json(f"{self.base_url}/chat/completions", payload, {"Authorization": f"Bearer {self.api_key}"})
        latency = (time.perf_counter() - start) * 1000
        usage = out.get("usage", {})
        return Completion(
            text=out["choices"][0]["message"]["content"],
            latency_ms=latency,
            prompt_tokens=int(usage.get("prompt_tokens", 0)),
            completion_tokens=int(usage.get("completion_tokens", 0)),
        )


class MockProvider(Provider):
    """Deterministic provider for tests: returns `responder(prompt)`."""

    name = "mock"

    def __init__(self, model="mock", responder=None, **kw):
        super().__init__(model, **kw)
        self.responder = responder or (lambda prompt: "")
        self.calls = 0

    def complete(self, prompt, system=None, json_mode=False):
        self.calls += 1
        text = self.responder(prompt)
        return Completion(text=text, latency_ms=1.0, prompt_tokens=len(prompt.split()), completion_tokens=len(text.split()))


class ResponseCache:
    """Append-only JSONL cache. One line per (key -> completion)."""

    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._data: dict[str, dict] = {}
        if self.path.exists():
            for line in self.path.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    rec = json.loads(line)
                    self._data[rec["key"]] = rec

    @staticmethod
    def key(provider: str, model: str, system: str | None, prompt: str, params: dict, json_mode: bool) -> str:
        blob = json.dumps([provider, model, system or "", prompt, params, json_mode], sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(blob.encode()).hexdigest()

    def get(self, key: str) -> dict | None:
        return self._data.get(key)

    def put(self, key: str, completion: Completion) -> None:
        rec = {"key": key, "text": completion.text, "latency_ms": round(completion.latency_ms, 1),
               "prompt_tokens": completion.prompt_tokens, "completion_tokens": completion.completion_tokens}
        self._data[key] = rec
        with self.path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")

    def __len__(self):
        return len(self._data)


class CachedProvider:
    """Wraps a provider with the cache. In replay mode a cache miss is an error."""

    def __init__(self, provider: Provider, cache: ResponseCache, replay: bool = False):
        self.provider = provider
        self.cache = cache
        self.replay = replay
        self.hits = 0
        self.misses = 0

    @property
    def label(self) -> str:
        return f"{self.provider.name}:{self.provider.model}"

    def complete(self, prompt: str, system: str | None = None, json_mode: bool = False) -> Completion:
        key = ResponseCache.key(self.provider.name, self.provider.model, system, prompt, self.provider.params(), json_mode)
        hit = self.cache.get(key)
        if hit is not None:
            self.hits += 1
            return Completion(text=hit["text"], latency_ms=hit["latency_ms"], prompt_tokens=hit["prompt_tokens"],
                              completion_tokens=hit["completion_tokens"], cached=True)
        if self.replay:
            raise ProviderError(
                "replay mode: no cached response for this prompt. Run the suite once against a live model "
                "(without --replay) and commit the cache file.")
        self.misses += 1
        comp = self.provider.complete(prompt, system=system, json_mode=json_mode)
        self.cache.put(key, comp)
        return comp


def build_provider(spec: dict) -> Provider:
    kind = spec.get("type", "ollama")
    common = {k: spec[k] for k in ("temperature", "max_tokens", "seed") if k in spec}
    if kind == "ollama":
        return OllamaProvider(spec["model"], base_url=spec.get("base_url"), **common)
    if kind in ("openai", "openai_compat"):
        return OpenAICompatProvider(spec["model"], base_url=spec.get("base_url"),
                                    api_key_env=spec.get("api_key_env", "OPENAI_API_KEY"), **common)
    raise ValueError(f"unknown provider type: {kind}")
