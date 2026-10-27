"""Versioned prompt files: prompts/<name>.<version>.md

File format:

    # system
    ...system text...
    # user
    ...user template with {{placeholders}}...

Values are substituted verbatim (dicts/lists are JSON-encoded). A prompt file
that has been used must never be edited — create <name>.v2.md instead."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

_SECTION = re.compile(r"^# (system|user)\s*$", re.MULTILINE)
_VAR = re.compile(r"\{\{\s*([a-zA-Z_][a-zA-Z0-9_]*)\s*\}\}")


@dataclass(frozen=True)
class Prompt:
    name: str
    version: str
    system: str
    user: str

    @property
    def id(self) -> str:
        return f"{self.name}.{self.version}"

    def render(self, variables: dict) -> list[dict]:
        def sub(text: str) -> str:
            def repl(m: re.Match) -> str:
                key = m.group(1)
                if key not in variables:
                    raise KeyError(f"prompt {self.id}: missing variable {key!r}")
                v = variables[key]
                return v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)
            return _VAR.sub(repl, text)

        return [
            {"role": "system", "content": sub(self.system).strip()},
            {"role": "user", "content": sub(self.user).strip()},
        ]


def load_prompt(prompts_dir: Path, name: str, version: str) -> Prompt:
    return _load(str(prompts_dir), name, version)


@lru_cache(maxsize=None)
def _load(prompts_dir: str, name: str, version: str) -> Prompt:
    path = Path(prompts_dir) / f"{name}.{version}.md"
    text = path.read_text(encoding="utf-8")
    parts = _SECTION.split(text)
    # parts: [preamble, 'system', body, 'user', body]
    sections = {parts[i]: parts[i + 1] for i in range(1, len(parts) - 1, 2)}
    if "system" not in sections or "user" not in sections:
        raise ValueError(f"{path}: needs '# system' and '# user' sections")
    return Prompt(name, version, sections["system"].strip(), sections["user"].strip())
