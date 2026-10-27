"""Loads config.yaml and .env. API keys are only ever read via `api_key()`,
and are never printed, logged or stored anywhere."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def load_dotenv(path: Path) -> None:
    """Minimal .env loader (no external dependency). Existing env vars win."""
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and not os.environ.get(key):
            os.environ[key] = value


@dataclass
class Config:
    raw: dict[str, Any]
    root: Path = field(default=PROJECT_ROOT)

    # ---- convenience accessors -------------------------------------------
    @property
    def target_lang(self) -> str:
        return self.raw["languages"]["target"]

    @property
    def native_langs(self) -> list[str]:
        return list(self.raw["languages"]["natives"])

    @property
    def cefr_levels(self) -> list[str]:
        return list(self.raw["cefr_levels"])

    @property
    def word_min_len(self) -> int:
        return int(self.raw["limits"]["word_min_len"])

    @property
    def word_max_len(self) -> int:
        return int(self.raw["limits"]["word_max_len"])

    @property
    def level_mix(self) -> dict[str, float]:
        return dict(self.raw["puzzle"]["level_mix"])

    @property
    def spelling_variant(self) -> str:
        return self.raw.get("spelling_variant", "first")

    def sources_for(self, lang: str) -> list[dict[str, Any]]:
        return list(self.raw.get("sources", {}).get(lang, []))

    def path(self, key: str) -> Path:
        p = Path(self.raw["paths"][key])
        return p if p.is_absolute() else self.root / p

    def api_key(self, provider: str) -> str | None:
        env_name = self.raw["providers"][provider].get("api_key_env")
        return os.environ.get(env_name) if env_name else None


def apply_target(raw: dict[str, Any], target: str) -> dict[str, Any]:
    """`--target <lang>` (decision 60): one working DB per target language and its own native languages
    and fingerprint languages, from config.yaml → targets.<lang>. Without --target the legacy single-target
    settings (languages / paths / senses) are used unchanged."""
    targets = raw.get("targets") or {}
    if target not in targets:
        raise ValueError(f"config.yaml → targets: {target!r} yok (var olanlar: {', '.join(targets) or '-'})")
    t = targets[target]
    raw = {**raw, "languages": {**raw["languages"], "target": target, "natives": list(t["natives"])},
           "paths": {**raw["paths"], "pipeline_db": t["pipeline_db"]},
           "senses": {**raw.get("senses", {}),
                      "fingerprint_langs": list(t.get("fingerprint_langs", t["natives"])),
                      "fingerprint_required": list(t.get("fingerprint_required", t["natives"][:1]))},
           "prompts": {**raw.get("prompts", {}), **(t.get("prompts") or {})},   # decision 62
           "prompts_by_native": dict(t.get("prompts_by_native") or {}),           # decision 65
           # decision 63: each target has its own pilot list (the English pilot words mean nothing elsewhere)
           "pilot": ({**raw.get("pilot", {}), "word_list": t["pilot_list"], "must_include": []}
                     if t.get("pilot_list") else raw.get("pilot", {})),
           "active_target": target}
    return raw


def load_config(path: str | Path | None = None, root: Path | None = None, target: str | None = None) -> Config:
    root = root or PROJECT_ROOT
    cfg_path = Path(path) if path else root / "config.yaml"
    load_dotenv(root / ".env")
    with open(cfg_path, encoding="utf-8") as f:
        raw = yaml.safe_load(f)
    if target:
        raw = apply_target(raw, target)
    return Config(raw=raw, root=root)
