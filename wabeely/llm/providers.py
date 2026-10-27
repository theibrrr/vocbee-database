"""Chat providers. Both OpenAI and DeepSeek speak the OpenAI Chat Completions
protocol, so one HTTP implementation (stdlib only) covers both; differences
(JSON mode, extra params, pricing, off-peak windows) come from config.yaml.

API keys are read from the environment at send time and are never logged,
stored or put in exceptions."""

from __future__ import annotations

import json
import os
import socket
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable

from wabeely.config import Config
from wabeely.llm.schema import strict_for_openai


class ProviderError(RuntimeError):
    def __init__(self, message: str, retryable: bool):
        super().__init__(message)
        self.retryable = retryable


@dataclass
class Usage:
    input_tokens: int = 0
    cached_tokens: int = 0
    output_tokens: int = 0
    reasoning_tokens: int = 0
    cache_write_tokens: int = 0   # OpenAI GPT-5.6+: written to the prompt cache, billed at cache_write × input


@dataclass
class Pricing:
    input: float = 0.0          # USD per 1M input tokens (cache miss)
    cached_input: float = 0.0   # USD per 1M cached input tokens
    output: float = 0.0         # USD per 1M output tokens (incl. reasoning)
    offpeak_discount: float | None = None      # e.g. 0.5 => half price off-peak
    peak_utc: list[str] = field(default_factory=list)  # ["01:00-04:00", ...]
    peak_weekdays_only: bool = True
    cache_write: float = 1.0    # multiplier of the input price for cache writes (OpenAI GPT-5.6+: 1.25)

    def is_peak(self, now: datetime) -> bool:
        if not self.peak_utc:
            return True
        now = now.astimezone(timezone.utc)
        if self.peak_weekdays_only and now.weekday() >= 5:
            return False
        minutes = now.hour * 60 + now.minute
        for window in self.peak_utc:
            a, b = window.split("-")
            ha, ma = map(int, a.split(":"))
            hb, mb = map(int, b.split(":"))
            if ha * 60 + ma <= minutes < hb * 60 + mb:
                return True
        return False

    def cost(self, u: Usage, now: datetime | None = None) -> float:
        fresh = max(u.input_tokens - u.cached_tokens - u.cache_write_tokens, 0)
        usd = (fresh * self.input + u.cache_write_tokens * self.input * self.cache_write
               + u.cached_tokens * self.cached_input + u.output_tokens * self.output) / 1e6
        if self.offpeak_discount and not self.is_peak(now or datetime.now(timezone.utc)):
            usd *= self.offpeak_discount
        return usd


@dataclass
class ProviderSpec:
    role: str                 # config key: deepseek | openai | arbiter
    provider: str             # deepseek | openai
    model: str
    base_url: str
    api_key_env: str
    json_mode: str            # json_schema | json_object
    params: dict[str, Any]
    pricing: Pricing
    timeout_s: float = 120.0
    prompt_cache: str | None = None   # "explicit": cache breakpoint after the system message (OpenAI GPT-5.6+)


def provider_spec(cfg: Config, role: str) -> ProviderSpec:
    providers = cfg.raw["providers"]
    entry = dict(providers[role])
    base_name = entry.get("provider", role)
    base = dict(providers[base_name]) if base_name != role else {}
    merged = {**base, **entry}
    pr = merged.get("pricing") or {}
    offpeak = merged.get("offpeak") or {}
    return ProviderSpec(
        role=role,
        provider=base_name,
        model=merged["model"],
        base_url=merged["base_url"].rstrip("/"),
        api_key_env=merged["api_key_env"],
        json_mode=merged.get("json_mode", "json_object"),
        params=dict(merged.get("params") or {}),
        pricing=Pricing(
            input=float(pr.get("input", 0)),
            cached_input=float(pr.get("cached_input", 0)),
            output=float(pr.get("output", 0)),
            offpeak_discount=offpeak.get("discount"),
            peak_utc=list(offpeak.get("peak_utc") or []),
            peak_weekdays_only=bool(offpeak.get("weekdays_only", True)),
            cache_write=float(pr.get("cache_write", 1.0)),
        ),
        timeout_s=float(merged.get("timeout_s", 120)),
        prompt_cache=merged.get("prompt_cache"),
    )


def build_body(spec: ProviderSpec, messages: list[dict], schema: dict, schema_name: str) -> dict:
    body: dict[str, Any] = {"model": spec.model, "messages": messages, **spec.params}
    if spec.json_mode == "json_schema":
        body["response_format"] = {
            "type": "json_schema",
            "json_schema": {"name": schema_name, "strict": True, "schema": strict_for_openai(schema)},
        }
    else:
        body["response_format"] = {"type": "json_object"}
    return body


def with_prompt_cache(body: dict, mode: str | None) -> dict:
    """OpenAI GPT-5.6+ (2026-10-19): implicit caching puts its breakpoint at the end of the last user message, which
    is different in every call of ours, so nothing was ever read back (TR run: 1,068 of 39.4M input tokens cached).
    Explicit mode caches the system message (prompt text, rules, examples; identical for every call of a prompt).
    A prefix shorter than 1,024 tokens is simply not cached. Applied at send time: the local LLM cache key
    (gateway) is computed from the body without these fields, so earlier results stay valid."""
    if mode != "explicit" or not body.get("messages"):
        return body
    msgs = [dict(m) for m in body["messages"]]
    first = msgs[0]
    if isinstance(first.get("content"), str):
        first["content"] = [{"type": "text", "text": first["content"],
                             "prompt_cache_breakpoint": {"mode": "explicit"}}]
    return {**body, "messages": msgs, "prompt_cache_options": {"mode": "explicit"}}


def parse_usage(data: dict) -> Usage:
    u = data.get("usage") or {}
    prompt_details = u.get("prompt_tokens_details") or {}
    completion_details = u.get("completion_tokens_details") or {}
    cached = prompt_details.get("cached_tokens")
    if cached is None:
        cached = u.get("prompt_cache_hit_tokens", 0)  # DeepSeek
    return Usage(
        input_tokens=int(u.get("prompt_tokens") or 0),
        cached_tokens=int(cached or 0),
        output_tokens=int(u.get("completion_tokens") or 0),
        reasoning_tokens=int(completion_details.get("reasoning_tokens") or 0),
        cache_write_tokens=int(prompt_details.get("cache_write_tokens")
                               or (u.get("input_tokens_details") or {}).get("cache_write_tokens") or 0),
    )


class HttpChatProvider:
    def __init__(self, spec: ProviderSpec):
        self.spec = spec

    def has_key(self) -> bool:
        return bool(os.environ.get(self.spec.api_key_env))

    def send(self, body: dict, meta: dict) -> tuple[str, Usage]:
        key = os.environ.get(self.spec.api_key_env)
        if not key:
            raise ProviderError(f"{self.spec.api_key_env} is not set (.env)", retryable=False)
        req = urllib.request.Request(
            f"{self.spec.base_url}/chat/completions",
            data=json.dumps(with_prompt_cache(body, self.spec.prompt_cache)).encode("utf-8"),
            headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=self.spec.timeout_s) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            detail = ""
            try:
                detail = e.read().decode("utf-8", "replace")[:500]
            except Exception:
                pass
            retryable = e.code in (408, 409, 429) or e.code >= 500
            raise ProviderError(f"HTTP {e.code} from {self.spec.provider}: {detail}", retryable) from None
        except (urllib.error.URLError, socket.timeout, TimeoutError, ConnectionError) as e:
            raise ProviderError(f"network error from {self.spec.provider}: {e}", retryable=True) from None
        choices = data.get("choices") or []
        text = ((choices[0].get("message") or {}).get("content") if choices else None) or ""
        if not text.strip():
            raise ProviderError("empty content", retryable=True)
        return text, parse_usage(data)


class FakeProvider:
    """For tests / dry runs: `responder(prompt_name, variables, role)` returns a dict."""

    def __init__(self, spec: ProviderSpec, responder: Callable[[str, dict, str], dict]):
        self.spec = spec
        self.responder = responder

    def has_key(self) -> bool:
        return True

    def send(self, body: dict, meta: dict) -> tuple[str, Usage]:
        out = self.responder(meta["prompt_name"], meta["variables"], self.spec.role)
        chars_in = sum(len(m["content"]) for m in body["messages"])
        text = json.dumps(out, ensure_ascii=False)
        return text, Usage(input_tokens=chars_in // 4, output_tokens=len(text) // 4)
