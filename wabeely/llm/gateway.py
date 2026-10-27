"""LLMGateway: the only way stages talk to models.

  * renders the versioned prompt, builds the provider body (JSON schema / JSON mode)
  * cache: sha256(provider + model + prompt_version + input) -> reuse an 'ok' call
  * exponential backoff with jitter on rate limits, 5xx, timeouts, empty or
    invalid JSON
  * logs every call (request body, raw response, tokens, cost) to llm_calls
  * enforces run.max_cost_usd as a hard budget
  * thread-safe: DB access is serialised with a lock; HTTP runs in parallel
"""

from __future__ import annotations

import hashlib
import json
import random
import re
import sqlite3
import threading
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from wabeely.config import Config
from wabeely.llm.prompts import load_prompt
from wabeely.llm.providers import HttpChatProvider, ProviderError, build_body, provider_spec
from wabeely.llm.schema import SchemaError, validate
from wabeely.llm.schemas import repair, schema_for


class LLMError(RuntimeError):
    pass


class BudgetExceeded(RuntimeError):
    pass


@dataclass
class RunTotals:
    calls: int = 0
    cache_hits: int = 0
    errors: int = 0
    cost_usd: float = 0.0
    by_role: dict[str, float] = field(default_factory=dict)


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _extract_json(text: str) -> dict:
    t = text.strip()
    if t.startswith("```"):
        t = re.sub(r"^```[a-zA-Z]*\s*", "", t)
        t = re.sub(r"\s*```$", "", t)
    try:
        return json.loads(t)
    except json.JSONDecodeError:
        m = re.search(r"\{.*\}", t, re.DOTALL)
        if not m:
            raise
        return json.loads(m.group(0))


class LLMGateway:
    def __init__(self, cfg: Config, conn: sqlite3.Connection, lock: threading.Lock | None = None,
                 providers: dict | None = None, sleep=time.sleep):
        self.cfg = cfg
        self.conn = conn
        self.lock = lock or threading.Lock()
        self.sleep = sleep
        llm_cfg = cfg.raw.get("llm", {})
        self.max_retries = int(llm_cfg.get("max_retries", 5))
        self.backoff_base = float(llm_cfg.get("backoff_base_s", 2.0))
        self.backoff_max = float(llm_cfg.get("backoff_max_s", 60.0))
        self.prompt_versions: dict[str, str] = dict(cfg.raw.get("prompts", {}))
        self.budget = cfg.raw.get("run", {}).get("max_cost_usd")
        self.totals = RunTotals()
        self.providers = providers or {
            role: HttpChatProvider(provider_spec(cfg, role)) for role in ("deepseek", "openai", "arbiter")
        }

    # ------------------------------------------------------------------
    def prompt_version(self, name: str) -> str:
        return self.prompt_versions.get(name, "v1")

    def spec(self, role: str):
        return self.providers[role].spec

    def call(self, role: str, prompt_name: str, variables: dict, *, stage: str,
             entity: str | None = None, entity_id: int | None = None, version: str | None = None) -> dict:
        """version: explicit prompt version (decision 65: per-native translate versions), else config."""
        provider = self.providers[role]
        spec = provider.spec
        version = version or self.prompt_version(prompt_name)
        prompt = load_prompt(Path(self.cfg.path("prompts_dir")), prompt_name, version)
        schema = schema_for(prompt_name, version)
        messages = prompt.render(variables)
        if spec.json_mode != "json_schema":
            messages[0]["content"] += (
                "\n\nReturn ONLY a json object that matches this JSON schema exactly "
                "(all keys required, no extra keys):\n" + json.dumps(schema, ensure_ascii=False)
            )
        body = build_body(spec, messages, schema, prompt_name)
        input_repr = json.dumps(body, sort_keys=True, ensure_ascii=False)
        cache_key = hashlib.sha256(
            f"{spec.provider}\n{spec.model}\n{prompt.id}\n{input_repr}".encode("utf-8")
        ).hexdigest()

        with self.lock:
            row = self.conn.execute(
                "SELECT parsed_json FROM llm_calls WHERE cache_key=? AND status='ok'", (cache_key,)
            ).fetchone()
            if row is not None:
                self.totals.cache_hits += 1
                return json.loads(row[0])
            if self.budget is not None and self.totals.cost_usd >= float(self.budget):
                raise BudgetExceeded(f"run.max_cost_usd={self.budget} reached (${self.totals.cost_usd:.4f})")

        meta = {"prompt_name": prompt_name, "variables": variables}
        attempts, last_err, text, usage, parsed = 0, None, None, None, None
        started = time.monotonic()
        spent = 0.0
        while attempts <= self.max_retries:
            attempts += 1
            try:
                text, usage = provider.send(body, meta)
                spent += spec.pricing.cost(usage)
                parsed = repair(prompt_name, _extract_json(text), variables)
                validate(parsed, schema)
                last_err = None
                break
            except ProviderError as e:
                last_err = str(e)
                if not e.retryable:
                    break
            except (json.JSONDecodeError, SchemaError) as e:
                last_err = f"invalid JSON output: {e}"
                parsed = None
            if attempts <= self.max_retries:
                delay = min(self.backoff_max, self.backoff_base * (2 ** (attempts - 1)))
                self.sleep(delay * (0.5 + random.random() / 2))
        latency = int((time.monotonic() - started) * 1000)

        status = "ok" if last_err is None else "error"
        with self.lock:
            self.conn.execute(
                """INSERT INTO llm_calls(cache_key, role, provider, model, prompt_name, prompt_version, stage,
                     entity, entity_id, request_json, response_text, parsed_json, input_tokens, cached_tokens,
                     output_tokens, reasoning_tokens, cost_usd, status, error, attempts, latency_ms, created_at)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (cache_key, role, spec.provider, spec.model, prompt_name, version, stage, entity, entity_id,
                 input_repr, text, json.dumps(parsed, ensure_ascii=False) if status == "ok" else None,
                 usage.input_tokens if usage else None, usage.cached_tokens if usage else None,
                 usage.output_tokens if usage else None, usage.reasoning_tokens if usage else None,
                 spent, status, last_err, attempts, latency, _now()),
            )
            self.conn.commit()
            self.totals.calls += 1
            self.totals.cost_usd += spent
            self.totals.by_role[role] = self.totals.by_role.get(role, 0.0) + spent
            if status != "ok":
                self.totals.errors += 1
        if status != "ok":
            raise LLMError(f"{role}/{prompt_name} failed after {attempts} attempts: {last_err}")
        return parsed
