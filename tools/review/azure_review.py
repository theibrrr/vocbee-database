"""Batch review through Azure AI Foundry (Responses API, flex tier), 2026-10-28. PAID: run only with the user's approval.

Same input and output as the Claude subagent review (tools/review/AGENT_REVIEW.md): it reads WORK/batches/batch_NNN.txt
and writes WORK/results_<model>_<effort>/batch_NNN.review.json, so merge_agent_results.py / collect_review.py work on it.
Models, prices and the service tier come from config.yaml → azure_review; the endpoint (full .../openai/v1/responses
URL) and key come from .env as <env>_endpoint and <env>_key and are never printed.

Every call (request hash, raw response, tokens, cost) is stored in build/azure_review.db; a batch already answered
with the same model, effort and prompt is not paid again.

    python tools/review/azure_review.py --ping sol astra
    python tools/review/azure_review.py review_work_azure_de_pilot/en --rules tools/review/RULES_translation_de.md --model sol --effort medium
    python tools/review/azure_review.py review_work_azure_de_pilot/en --rules ... --model sol --verify results_sol_medium
    python tools/review/azure_review.py --costs
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import socket
import sqlite3
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from wabeely.config import PROJECT_ROOT, load_config  # noqa: E402

DB_PATH = PROJECT_ROOT / "build" / "azure_review.db"

INSTRUCTIONS = """You are an expert lexicographer reviewing a learner's dictionary for Wabeely, a word puzzle and
language-learning app. The rules below say exactly what to check. The user message is one batch of entries.

Each entry starts with its key in square brackets, e.g. [biology:science_of_life], followed by part of speech, CEFR
level, an English gloss, a definition, an example sentence and the translations. Entries under the same "## WORD"
are sibling senses of one word: consider them together.

Check EVERY entry against the rules. Report only real problems, each with a corrected value. Be conservative and
precise: most entries need no change. Do not report what is correct or only a matter of taste.

Output (JSON):
- reviewed: the number of entries you checked;
- fixes: one object per field to change, with
  - key: copied exactly from the square brackets;
  - field: the field named by the rules (for example translation_de);
  - new_value: the corrected value (for a translation, the new primary; repeat the old primary unchanged when only
    the alternatives change);
  - alternatives: for a translation, the complete new list of 0-3 alternatives; otherwise [];
  - form_used: for an example sentence, the exact form of the word in your sentence; otherwise "";
  - severity: "error" (wrong, misleading, misspelled, not a dictionary form) or "improvement" (correct but clearly
    worse than an obvious better choice);
  - reason: a short English reason.

RULES
=====
"""

# v2 (2026-10-28, user: "taşıma suyla değirmen dönmez, generalize olmalı"): what the data is, how it was made and
# what the reference is, instead of one rule per mistake; language-agnostic so ES/FR use it unchanged.
INSTRUCTIONS_V2 = """You are a senior bilingual lexicographer doing the final quality check of Wabeely's dictionary.

What Wabeely is: an offline word puzzle and vocabulary app. Each entry is one sense of a word in the language being
learned. A learner sees the translation into their native language as a hint in the puzzle and, with the
alternatives, in the summary after the puzzle. So a translation must be exactly what a good printed bilingual
dictionary gives as the equivalent of THIS sense, and nothing a learner could be misled by.

How the entries were made: two independent language models produced every translation and agreed on it; many entries
were also checked by an earlier review. Most entries are therefore correct: expect a few percent to need a change.
A false correction is as harmful as a missed error, because it replaces a correct dictionary entry.

How to judge:
- The sense is fixed by its key, gloss, definition and example together. Never reinterpret it; read the gloss
  carefully when the word has several meanings (the other senses under the same "## WORD" show what this one is not).
- The reference is a standard modern bilingual dictionary of the native language (for German: Duden, PONS,
  Langenscheidt; similar standard works for other languages). Any form such a dictionary prints as the equivalent
  is acceptable, including its conventions for headwords: base forms, compound-word prefixes with a hyphen where the
  language has no standalone adjective, attributive-only forms, lower-case interjections and so on.
- Change something only when a second expert lexicographer would clearly agree that it is wrong or clearly worse:
  wrong meaning, wrong sense, a form no dictionary would print, a misspelling, an archaic, offensive or regional
  word where a neutral everyday one exists, or a wrong alternative. Do not change what is acceptable, a matter of
  taste, or a reordering of equally good words.

The rules below say what to check for this batch. The user message is one batch of entries.

Each entry starts with its key in square brackets, e.g. [biology:science_of_life], followed by part of speech, CEFR
level, an English gloss, a definition, an example sentence and the translations.

Output (JSON):
- reviewed: the number of entries you checked;
- fixes: one object per field to change, with
  - key: copied exactly from the square brackets;
  - field: the field named by the rules (for example translation_de);
  - new_value: the corrected value (for a translation, the new primary; repeat the old primary unchanged when only
    the alternatives change);
  - alternatives: for a translation, the complete new list of 0-3 alternatives; otherwise [];
  - form_used: for an example sentence, the exact form of the word in your sentence; otherwise "";
  - severity: "error" (wrong, misleading, misspelled, not a dictionary form) or "improvement" (correct but clearly
    worse than an obvious better choice);
  - reason: a short English reason.

RULES
=====
"""

# v3 (2026-10-28, user: "book kelimesine araba demek büyük sorun! Benim asıl metriğim o"): meaning first. Same context
# as v2; the judging part puts wrong meaning above everything and leaves out order, casing and taste. The examples are
# words that are not in the test sets (review_work_azure_de_*).
INSTRUCTIONS_V3 = INSTRUCTIONS_V2.split("How to judge:")[0] + """What matters most is MEANING. A learner who is shown a
word with the wrong meaning learns something false; a hyphen or a capital letter does not matter nearly as much.

How to check each entry:
1. First fix the sense for yourself in a few words, from the key, gloss, definition and example together (the other
   senses under the same "## WORD" show what this one is not). Never reinterpret it.
2. MEANING (the main check). The primary translation must mean exactly this sense. It is an error when it:
   - means something else, or another sense of a word with several meanings;
   - is a related but different concept (a lawyer is not a judge, a ladder is not a staircase, a cooker is not a
     cook, a library is not a bookshop, "sensitive" is not "sensible");
   - is clearly too broad or too narrow, or has another part of speech than the sense (a noun for an adjective);
   - is offensive or outdated where a neutral everyday word exists.
   Every alternative must also be a true equivalent of THIS sense. An alternative with another meaning (a pencil for
   a pen, "eventual" for "possible", to lend for to rent) is an error: remove it.
3. FORM (secondary). Only a clear misspelling or a form no standard bilingual dictionary would print. The dictionary
   conventions of the native language are correct (base forms, compound-word prefixes with a hyphen, attributive-only
   forms, lower- or upper-case headwords as the dictionary prints them).
4. Never report: the order of equally good words, casing or punctuation that a dictionary would also accept, or a
   matter of taste. A false correction replaces a correct entry: when the current value is acceptable, leave it.

""" + "The rules below say" + INSTRUCTIONS_V2.split("The rules below say")[1]

# v4 (2026-10-28, decision 84): v3 plus two general principles from Claude's last review of DE and the ES pilot:
# correct translations that fit the example were removed for a "more general" word (decken, Hustensaft, Facharzt,
# food poisoning), and a translation whose first meaning is something else was missed. Examples are not in the test sets.
INSTRUCTIONS_V4 = INSTRUCTIONS_V3.replace("""   - is offensive or outdated where a neutral everyday word exists.
""", """   - is offensive or outdated where a neutral everyday word exists;
   - is a word whose first, everyday meaning in the native language is something else, so a learner would misread it
     (German "Gift" means poison, not present; Spanish "embarazada" means pregnant, not embarrassed), even if a
     dictionary also lists this sense for it.
""").replace("""4. Never report:""", """4. The example sentence is a real use of this sense. Never remove or demote a correct translation that fits the
   example in favour of a more general word; if the general word is also right, add it as an alternative instead.
5. Never report:""")
assert INSTRUCTIONS_V4 != INSTRUCTIONS_V3 and "Gift" in INSTRUCTIONS_V4 and "5. Never report" in INSTRUCTIONS_V4

INSTRUCTIONS_BY_VERSION = {"v1": INSTRUCTIONS, "v2": INSTRUCTIONS_V2, "v3": INSTRUCTIONS_V3, "v4": INSTRUCTIONS_V4}

SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["reviewed", "fixes"],
    "properties": {
        "reviewed": {"type": "integer"},
        "fixes": {"type": "array", "items": {
            "type": "object",
            "additionalProperties": False,
            "required": ["key", "field", "new_value", "alternatives", "form_used", "severity", "reason"],
            "properties": {
                "key": {"type": "string"},
                "field": {"type": "string"},
                "new_value": {"type": "string"},
                "alternatives": {"type": "array", "items": {"type": "string"}},
                "form_used": {"type": "string"},
                "severity": {"type": "string", "enum": ["error", "improvement"]},
                "reason": {"type": "string"},
            }}},
    },
}

# decision 98: the second reviewer also judges every note of the first one (prompts/dictionary_review.v2.md)
SENSE_SCHEMA = json.loads(json.dumps(SCHEMA))
_sense_item = SENSE_SCHEMA['properties']['fixes']['items']
for _name in ('target', 'old_value', 'confidence', 'source'):
    _sense_item['required'].append(_name)
    _sense_item['properties'][_name] = {'type': 'string'}
_sense_item['properties']['confidence']['enum'] = ['high', 'low']
_sense_item['properties']['severity']['enum'] = ['error']

SCHEMA_NOTES = json.loads(json.dumps(SCHEMA))
SCHEMA_NOTES["required"].append("note_decisions")
SCHEMA_NOTES["properties"]["note_decisions"] = {"type": "array", "items": {
    "type": "object", "additionalProperties": False, "required": ["key", "field", "verdict", "reason"],
    "properties": {"key": {"type": "string"}, "field": {"type": "string"},
                   "verdict": {"type": "string", "enum": ["accept", "reject"]}, "reason": {"type": "string"}}}}

# decision 118: the senior editor of the sense-packet review judges the first reviewer's notes (sense_packet_verify)
SENSE_SCHEMA_NOTES = json.loads(json.dumps(SENSE_SCHEMA))
SENSE_SCHEMA_NOTES["required"].append("note_decisions")
SENSE_SCHEMA_NOTES["properties"]["note_decisions"] = SCHEMA_NOTES["properties"]["note_decisions"]


SENSE_CHECKS_SCHEMA = json.loads(json.dumps(SENSE_SCHEMA))   # sense_packet_review.v2+: a checklist entry per sense
SENSE_CHECKS_SCHEMA["required"].append("checks")
SENSE_CHECKS_SCHEMA["properties"]["checks"] = {"type": "array", "items": {
    "type": "object", "additionalProperties": False, "required": ["key", "target", "natives"],
    "properties": {"key": {"type": "string"},
                   "target": {"type": "string", "enum": ["ok", "issue", "uncertain"]},
                   "natives": {"type": "array", "items": {
                       "type": "object", "additionalProperties": False, "required": ["lang", "status"],
                       "properties": {"lang": {"type": "string"}, "status": {"type": "string",
                           "enum": ["ok", "issue", "uncertain", "unavailable"]}}}}}}}


SENSE_CHECKED_SCHEMA = json.loads(json.dumps(SENSE_SCHEMA))   # sense_packet_review.v3+: the keys read, in order
SENSE_CHECKED_SCHEMA["required"].append("checked")
SENSE_CHECKED_SCHEMA["properties"]["checked"] = {"type": "array", "items": {"type": "string"}}


SENSE_FLAG_SCHEMA = {   # sense_packet_review.v4+: flags only (decision 118)
    "type": "object", "additionalProperties": False, "required": ["reviewed", "checked", "flags"],
    "properties": {
        "reviewed": {"type": "integer"},
        "checked": {"type": "array", "items": {"type": "string"}},
        "flags": {"type": "array", "items": {
            "type": "object", "additionalProperties": False, "required": ["key", "fields", "problem", "confidence"],
            "properties": {"key": {"type": "string"}, "fields": {"type": "array", "items": {"type": "string"}},
                           "problem": {"type": "string"}, "confidence": {"type": "string", "enum": ["high", "low"]}}}}}}


def sense_check_gaps(checks: list[dict], expected: list[str], target: str) -> list[str]:
    """Keys of the batch without exactly one checks entry covering the four native languages (warning only)."""
    wanted = {"en", "tr", "de", "es", "fr"} - {target}
    seen = {}
    for c in checks:
        seen.setdefault(c["key"], []).append({n["lang"] for n in c["natives"]})
    return [k for k in expected if len(seen.get(k, [])) != 1 or seen[k][0] != wanted]


def flagged_blocks(batch: str, keys: set[str]) -> str:
    """The TARGET line plus only the ## WORD blocks that contain one of the keys (whole words, siblings included)."""
    head, *blocks = batch.split("\n## WORD: ")
    keep = [b for b in blocks if any(f"[{k}]" in b for k in keys)]
    return head.rstrip("\n") + "\n" + "".join("\n## WORD: " + b.rstrip("\n") + "\n" for b in keep)


# Explicit coverage is needed before a final verification batch counts as done.
FINAL_SCHEMA = json.loads(json.dumps(SCHEMA))
FINAL_SCHEMA["required"].append("checks")
FINAL_SCHEMA["properties"]["checks"] = {"type": "array", "items": {
    "type": "object", "additionalProperties": False, "required": ["key", "target", "natives"],
    "properties": {"key": {"type": "string"},
                   "target": {"type": "string", "enum": ["ok", "issue", "uncertain"]},
                   "natives": {"type": "array", "items": {
                       "type": "object", "additionalProperties": False, "required": ["lang", "status"],
                       "properties": {"lang": {"type": "string"}, "status": {"type": "string",
                           "enum": ["ok", "issue", "uncertain", "unavailable"]}}}}}}}


def validate_final_coverage(result: dict, expected: list[str], entries: dict) -> None:
    checks = result.get("checks") or []
    keys = [x["key"] for x in checks]
    if result.get("reviewed") != len(expected) or len(keys) != len(set(keys)) or keys != expected:
        raise ValueError("final verification coverage: missing, duplicate, reordered or unexpected keys")
    for x in checks:
        item = entries[x["key"]]
        langs = [n["lang"] for n in x["natives"]]
        wanted = {"en", "tr", "de", "es", "fr"} - {item["lang"]}
        if len(langs) != 4 or set(langs) != wanted:
            raise ValueError(f"final verification coverage: wrong native languages for {x['key']}")
    if any(f["key"] not in expected for f in result.get("fixes", [])):
        raise ValueError("final verification fixes reference an unassigned key")

# decision 100: a decision on each listed item (prompts/dictionary_followup.v1.md)
FOLLOWUP_SCHEMA = {"type": "object", "additionalProperties": False, "required": ["decisions"], "properties": {
    "decisions": {"type": "array", "items": {
        "type": "object", "additionalProperties": False,
        "required": ["item", "key", "field", "verdict", "new_value", "alternatives", "form_used", "confidence", "reason"],
        "properties": {"item": {"type": "integer"}, "key": {"type": "string"}, "field": {"type": "string"},
                       "verdict": {"type": "string", "enum": ["accept", "reject", "amend"]},
                       "new_value": {"type": "string"}, "alternatives": {"type": "array", "items": {"type": "string"}},
                       "form_used": {"type": "string"}, "confidence": {"type": "string", "enum": ["high", "low"]},
                       "reason": {"type": "string"}}}}}}

# Second, skeptical pass over the reviewer's proposals only (same idea as tools/review/AGENT_VERIFY.md).
VERIFY_TASK = """Your task now: another reviewer read the
batch and proposed the fixes listed after it. Decide on EACH proposed fix:
- accept: the current value really has the problem and the proposed value is correct and clearly better;
- amend: there is a real problem but the proposed value needs correcting; give the corrected value;
- reject: the current value is acceptable (correct, a dictionary convention, or only a matter of taste), or the
  proposed value is not clearly better or breaks a rule. When in doubt, reject.

Output (JSON): decisions, one per proposed fix, with key and field copied exactly; verdict; new_value, alternatives and
form_used as they should be applied (for accept, copy the proposal; for reject, copy the proposal unchanged); reason:
a short English reason.

RULES
=====
"""
VERIFY_BY_VERSION = {v: INSTRUCTIONS_BY_VERSION[v].split("The rules below say")[0] + VERIFY_TASK for v in ("v2", "v3", "v4")}

VERIFY_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["decisions"],
    "properties": {
        "decisions": {"type": "array", "items": {
            "type": "object",
            "additionalProperties": False,
            "required": ["key", "field", "verdict", "new_value", "alternatives", "form_used", "reason"],
            "properties": {
                "key": {"type": "string"},
                "field": {"type": "string"},
                "verdict": {"type": "string", "enum": ["accept", "amend", "reject"]},
                "new_value": {"type": "string"},
                "alternatives": {"type": "array", "items": {"type": "string"}},
                "form_used": {"type": "string"},
                "reason": {"type": "string"},
            }}},
    },
}


class CallError(RuntimeError):
    def __init__(self, message: str, retryable: bool):
        super().__init__(message)
        self.retryable = retryable


def open_db() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(exist_ok=True)
    c = sqlite3.connect(DB_PATH, timeout=120)
    c.execute("""CREATE TABLE IF NOT EXISTS calls (
        id INTEGER PRIMARY KEY, created_at TEXT, model TEXT, effort TEXT, tier TEXT, work TEXT, batch TEXT,
        req_hash TEXT, ok INTEGER, error TEXT, response TEXT, service_tier TEXT, seconds REAL,
        input_tokens INTEGER, cached_tokens INTEGER, output_tokens INTEGER, reasoning_tokens INTEGER, cost_usd REAL)""")
    c.execute("CREATE INDEX IF NOT EXISTS calls_hash ON calls(req_hash, ok)")
    return c


def model_cfg(cfg, name: str, tier: str | None = None) -> dict:
    az = cfg.raw["azure_review"]
    m = dict(az["models"][name])
    tier = tier or az.get("service_tier") or "default"
    factor = float(az.get("flex_discount", 0.5)) if tier == "flex" else 1.0
    m.update(name=name, tier=tier, timeout_s=float(az.get("timeout_s", 900)),
             pricing={k: v * factor for k, v in m["pricing"].items()})
    return m


def cost_of(m: dict, usage: dict) -> float:
    p = m["pricing"]
    cached = usage["cached_tokens"]
    return ((usage["input_tokens"] - cached) * p["input"] + cached * p["cached_input"]
            + usage["output_tokens"] * p["output"]) / 1e6


def build_body(m: dict, system: str, user: str, effort: str, max_out: int, schema: dict = SCHEMA,
               schema_name: str = "review") -> dict:
    """prompt_cache_key: requests with the same key are routed to the same cache, so the system message (identical in
    every batch of a run) is read from the prompt cache after the first call (2026-10-28: without it, cached 0)."""
    body = {
        "prompt_cache_key": "wabeely-" + hashlib.sha256(system.encode("utf-8")).hexdigest()[:16],
        "model": m["model"],
        "input": [{"role": "developer", "content": system}, {"role": "user", "content": user}],
        "reasoning": {"effort": effort},
        "text": {"format": {"type": "json_schema", "name": schema_name, "strict": True, "schema": schema}},
        "max_output_tokens": max_out,
        "store": False,
        "service_tier": m["tier"],
    }
    return body


def send(m: dict, body: dict) -> tuple[dict, float]:
    url = os.environ.get(f"{m['env']}_endpoint")
    key = os.environ.get(f"{m['env']}_key")
    if not url or not key:
        raise CallError(f"{m['env']}_endpoint / {m['env']}_key is not set (.env)", retryable=False)
    if not url.rstrip("/").endswith("/responses"):   # a base URL (.../openai/v1) is fine too
        url = url.rstrip("/") + "/responses"
    req = urllib.request.Request(url, data=json.dumps(body).encode("utf-8"), method="POST",
                                 headers={"Content-Type": "application/json", "api-key": key})
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=m["timeout_s"]) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        try:
            detail = e.read().decode("utf-8", "replace")[:600]
        except Exception:
            detail = ""
        raise CallError(f"HTTP {e.code}: {detail}", e.code in (408, 409, 429) or e.code >= 500) from None
    except (urllib.error.URLError, socket.timeout, TimeoutError, ConnectionError) as e:
        raise CallError(f"network error: {e}", retryable=True) from None
    return data, time.time() - t0


def parse(data: dict) -> tuple[str, dict]:
    if data.get("status") not in (None, "completed"):
        raise CallError(f"status {data.get('status')}: {data.get('incomplete_details')}", retryable=False)
    text = "".join(c.get("text", "") for item in data.get("output") or [] if item.get("type") == "message"
                   for c in item.get("content") or [] if c.get("type") == "output_text")
    u = data.get("usage") or {}
    usage = dict(input_tokens=int(u.get("input_tokens") or 0),
                 cached_tokens=int((u.get("input_tokens_details") or {}).get("cached_tokens") or 0),
                 output_tokens=int(u.get("output_tokens") or 0),
                 reasoning_tokens=int((u.get("output_tokens_details") or {}).get("reasoning_tokens") or 0))
    return text, usage


def call(m: dict, body: dict, tries: int = 6, patient: bool = False) -> tuple[dict, float]:
    """patient (decision 95, user: "Flex çalışmazsa çalışana kadar beklesin. Standarda geçmesin."): retryable errors
    are retried without limit, at most every 5 minutes, and never on another tier."""
    wait, attempt = 15, 0
    while True:
        try:
            return send(m, body)
        except CallError as e:
            attempt += 1
            if not e.retryable or (attempt >= tries and not patient):
                raise
            print(f"  {m['name']}: {str(e)[:120]} — {wait} sn sonra tekrar", flush=True)
            time.sleep(wait)
            wait = min(wait * 2, 300)


def ping(cfg, names: list[str], tier: str | None) -> None:
    for name in names:
        m = model_cfg(cfg, name, tier)
        body = build_body(m, "Reply with JSON only.", 'Return {"reviewed": 0, "fixes": []}.', "low", 2000)
        try:
            data, secs = call(m, body)
            text, usage = parse(data)
            print(f"{name}: ok {secs:.1f} sn | model {data.get('model')} | service_tier {data.get('service_tier')} | "
                  f"tokens in {usage['input_tokens']} out {usage['output_tokens']} | ${cost_of(m, usage):.5f} | {text[:60]}")
        except CallError as e:
            print(f"{name}: HATA {e}")


def prompt_messages(prompt: str, batch: str) -> tuple[str, str]:
    """prompts/<name>.<version>.md (e.g. dictionary_review.v1, decision 98): the whole system message and the user
    message come from the prompt file instead of INSTRUCTIONS + a rules file."""
    from wabeely.llm.prompts import load_prompt  # noqa: PLC0415
    name, version = prompt.rsplit(".", 1)
    msgs = load_prompt(PROJECT_ROOT / "prompts", name, version).render({"batch": batch})
    return (next(x["content"] for x in msgs if x["role"] == "system"),
            next(x["content"] for x in msgs if x["role"] == "user"))


def review(cfg, work: Path, rules: Path | None, name: str, effort: str, workers: int, max_out: int, only: list[str],
           tier: str | None, version: str, tag: str, verify: str | None = None, prompt: str | None = None,
           patient: bool = False, max_cost: float | None = None, notes_from: str | None = None,
           schema: str = "review") -> None:
    """verify: a results folder of WORK (e.g. results_sol_medium); its proposals are judged and written next to them
    as batch_NNN.verify.json (merge_agent_results.py format). prompt: see prompt_messages (no verify). max_cost: no
    new call once this run has spent that much."""
    m = model_cfg(cfg, name, tier)
    if prompt:
        if verify:
            raise SystemExit("--prompt has no verify mode")
        system = None
        stem, ver = prompt.rsplit(".", 1)
        kind = "_verify" if stem == "sense_packet_verify" else ""   # keep apart from a sense_packet_review run
        out_dir = work / f"results_{name}_{effort}{kind}_{ver}{tag}"
    elif verify:
        system = VERIFY_BY_VERSION[version] + rules.read_text(encoding="utf-8")
        out_dir = work / verify
    else:
        system = INSTRUCTIONS_BY_VERSION[version] + rules.read_text(encoding="utf-8")
        out_dir = work / f"results_{name}_{effort}{tag}"
    out_dir.mkdir(exist_ok=True)
    entries = json.loads((work / "entries.json").read_text(encoding="utf-8"))
    db = open_db()
    jobs = []
    for bf in sorted((work / "batches").glob("batch_*.txt")):
        if only and bf.stem not in only:
            continue
        if verify:
            rp = out_dir / f"{bf.stem}.review.json"
            fixes = json.loads(rp.read_text(encoding="utf-8"))["fixes"] if rp.exists() else []
            if not fixes:
                continue
            user = (bf.read_text(encoding="utf-8") + "\n\nPROPOSED FIXES\n=============\n"
                    + json.dumps(fixes, ensure_ascii=False, indent=1))
            body = build_body(m, system, user, effort, max_out, VERIFY_SCHEMA, "verify")
        elif prompt and notes_from and prompt.startswith("sense_packet_verify."):   # decision 118
            rp = work / notes_from / f"{bf.stem}.review.json"
            fixes = json.loads(rp.read_text(encoding="utf-8"))["fixes"] if rp.exists() else []
            if not fixes:
                continue   # nothing flagged: the batch is not sent
            notes = [{k: x.get(k, "") for k in ("key", "field", "old_value", "new_value", "alternatives", "form_used",
                                                 "confidence", "reason")} for x in fixes]
            user = (flagged_blocks(bf.read_text(encoding="utf-8"), {x["key"] for x in fixes})
                    + "\n\nJUNIOR EDITOR'S NOTES\n=====================\n" + json.dumps(notes, ensure_ascii=False, indent=1))
            body = build_body(m, *prompt_messages(prompt, user), effort, max_out, SENSE_SCHEMA_NOTES, "sense_verify")
        elif prompt and notes_from:   # decision 98: the first reviewer's fixes as the junior editor's notes
            rp = work / notes_from / f"{bf.stem}.review.json"
            notes = [{k: x[k] for k in ("key", "field", "new_value", "alternatives", "reason")}
                     for x in (json.loads(rp.read_text(encoding="utf-8"))["fixes"] if rp.exists() else [])]
            user = (bf.read_text(encoding="utf-8") + "\n\nJUNIOR EDITOR'S NOTES\n=====================\n"
                    + (json.dumps(notes, ensure_ascii=False, indent=1) if notes else "(none)"))
            body = build_body(m, *prompt_messages(prompt, user), effort, max_out, SCHEMA_NOTES, "review_notes")
        elif prompt and schema == "final":
            body = build_body(m, *prompt_messages(prompt, bf.read_text(encoding="utf-8")), effort, max_out,
                              FINAL_SCHEMA, "final_verification")
        elif prompt and schema == "followup":
            body = build_body(m, *prompt_messages(prompt, bf.read_text(encoding="utf-8")), effort, max_out,
                              FOLLOWUP_SCHEMA, "followup")
        elif prompt == "sense_packet_review.v2":   # decision 118: per-sense, per-language checklist
            body = build_body(m, *prompt_messages(prompt, bf.read_text(encoding="utf-8")), effort, max_out,
                              SENSE_CHECKS_SCHEMA, "sense_review_checks")
        elif prompt and prompt.startswith("sense_packet_review.v") and int(prompt.rsplit(".v", 1)[1]) >= 4:
            body = build_body(m, *prompt_messages(prompt, bf.read_text(encoding="utf-8")), effort, max_out,
                              SENSE_FLAG_SCHEMA, "sense_flags")   # v4+: flag only, Claude decides and corrects
        elif prompt and prompt.startswith("sense_packet_review.") and prompt != "sense_packet_review.v1":
            body = build_body(m, *prompt_messages(prompt, bf.read_text(encoding="utf-8")), effort, max_out,
                              SENSE_CHECKED_SCHEMA, "sense_review_checked")   # v3+: list of checked keys
        elif prompt and (schema == "sense" or prompt.startswith("sense_packet_review.")):
            body = build_body(m, *prompt_messages(prompt, bf.read_text(encoding="utf-8")), effort, max_out,
                              SENSE_SCHEMA, "sense_review")
        elif prompt:
            body = build_body(m, *prompt_messages(prompt, bf.read_text(encoding="utf-8")), effort, max_out)
        else:
            body = build_body(m, system, bf.read_text(encoding="utf-8"), effort, max_out)
        h = hashlib.sha256(json.dumps(body, sort_keys=True).encode("utf-8")).hexdigest()
        row = db.execute("SELECT response FROM calls WHERE req_hash=? AND ok=1 ORDER BY id DESC LIMIT 1", (h,)).fetchone()
        jobs.append((bf, body, h, json.loads(row[0]) if row else None))

    spent = [0.0]

    def run(job):
        bf, body, h, cached = job
        if cached is not None:
            return job, cached, 0.0, None
        if max_cost is not None and spent[0] >= max_cost:
            return job, None, 0.0, f"budget: ${spent[0]:.2f} >= --max-cost ${max_cost:.2f}, not sent"
        try:
            data, secs = call(m, body, patient=patient)
            return job, data, secs, None
        except CallError as e:
            return job, None, 0.0, str(e)

    total = 0.0
    # one fresh call first so the prompt cache is written before the parallel calls read it
    first = [j for j in jobs if j[3] is None][:1]
    groups = [first, [j for j in jobs if not any(j is f for f in first)]]
    with ThreadPoolExecutor(max_workers=workers) as ex:
        for group in groups:
            for fut in as_completed([ex.submit(run, j) for j in group]):
                (bf, body, h, cached), data, secs, err = fut.result()
                now = datetime.now(timezone.utc).isoformat(timespec="seconds")
                if err:
                    db.execute("INSERT INTO calls (created_at, model, effort, tier, work, batch, req_hash, ok, error) "
                               "VALUES (?,?,?,?,?,?,?,0,?)", (now, name, effort, m.get("tier"), str(work), bf.stem, h, err))
                    db.commit()
                    print(f"{bf.stem}: HATA {err[:200]}", flush=True)
                    continue
                try:
                    text, usage = parse(data)
                    result = json.loads(text)
                except (CallError, json.JSONDecodeError) as e:
                    print(f"{bf.stem}: yanıt okunamadı: {e}", flush=True)
                    continue
                cost = cost_of(m, usage)
                if cached is None:
                    db.execute("INSERT INTO calls (created_at, model, effort, tier, work, batch, req_hash, ok, response, "
                               "service_tier, seconds, input_tokens, cached_tokens, output_tokens, reasoning_tokens, cost_usd) "
                               "VALUES (?,?,?,?,?,?,?,1,?,?,?,?,?,?,?,?)",
                               (now, name, effort, m.get("tier"), str(work), bf.stem, h, json.dumps(data, ensure_ascii=False),
                                data.get("service_tier"), secs, usage["input_tokens"], usage["cached_tokens"],
                                usage["output_tokens"], usage["reasoning_tokens"], cost))
                    db.commit()
                    total += cost
                    spent[0] = total
                if verify:
                    (out_dir / f"{bf.stem}.verify.json").write_text(json.dumps(result, ensure_ascii=False, indent=2),
                                                                     encoding="utf-8")
                    v = [d["verdict"] for d in result["decisions"]]
                    print(f"{bf.stem} doğrulama: kabul {v.count('accept')}, düzeltme {v.count('amend')}, "
                          f"red {v.count('reject')} | in {usage['input_tokens']} (önbellek {usage['cached_tokens']}) "
                          f"out {usage['output_tokens']} | ${cost:.4f}", flush=True)
                    continue
                if schema == "followup":
                    (out_dir / f"{bf.stem}.decisions.json").write_text(json.dumps(
                        {"batch": bf.stem, "decisions": result["decisions"]}, ensure_ascii=False, indent=2), encoding="utf-8")
                    v = [d["verdict"] for d in result["decisions"]]
                    low = sum(d["confidence"] == "low" for d in result["decisions"])
                    print(f"{bf.stem}: kabul {v.count('accept')}, düzeltme {v.count('amend')}, red {v.count('reject')}, "
                          f"emin değil {low} | {secs:.0f} sn | tier {data.get('service_tier')} | in {usage['input_tokens']} "
                          f"(önbellek {usage['cached_tokens']}) out {usage['output_tokens']} | ${cost:.4f}", flush=True)
                    continue
                if "flags" in result:   # v4+ flag-only: no corrections; keep the shape the readers expect
                    result["fixes"] = []
                unknown = [f["key"] for f in result["fixes"] + result.get("flags", []) if f["key"] not in entries]
                saved = {"batch": bf.stem, "reviewed": result["reviewed"], "fixes": result["fixes"]}
                if "flags" in result:
                    saved["flags"] = result["flags"]
                if schema == "final":
                    expected = json.loads((work / "coverage.json").read_text(encoding="utf-8"))[bf.stem]
                    try:
                        validate_final_coverage(result, expected, entries)
                    except (ValueError, KeyError) as e:
                        (out_dir / f"{bf.stem}.coverage_error.json").write_text(
                            json.dumps({"error": str(e), "result": result}, ensure_ascii=False, indent=2), encoding="utf-8")
                        print(f"{bf.stem}: COVERAGE ERROR {e}", flush=True)
                        continue
                    saved["checks"] = result["checks"]
                if "note_decisions" in result:
                    saved["note_decisions"] = result["note_decisions"]
                if "checked" in result:
                    saved["checked"] = result["checked"]
                    idx = {b["batch"]: b["keys"] for b in json.loads((work / "index.json").read_text(encoding="utf-8"))}
                    saved["check_gaps"] = [k for k in idx.get(bf.stem, []) if k not in set(result["checked"])]
                    if saved["check_gaps"]:
                        print(f"{bf.stem}: UYARI kontrol listesinde eksik {len(saved['check_gaps'])} anlam", flush=True)
                if "checks" in result and schema != "final":
                    saved["checks"] = result["checks"]
                    idx = {b["batch"]: b["keys"] for b in json.loads((work / "index.json").read_text(encoding="utf-8"))}
                    gaps = sense_check_gaps(result["checks"], idx.get(bf.stem, []),
                                            next(iter(entries.values()))["target"] if entries else "")
                    saved["check_gaps"] = gaps
                    if gaps:
                        print(f"{bf.stem}: UYARI kontrol listesinde eksik/hatalı {len(gaps)} anlam", flush=True)
                (out_dir / f"{bf.stem}.review.json").write_text(json.dumps(saved, ensure_ascii=False, indent=2),
                                                                 encoding="utf-8")
                print(f"{bf.stem}: {result['reviewed']} kontrol, {len(result['fixes'])} öneri"
                      f"{', ' + str(len(result['flags'])) + ' işaret' if 'flags' in result else ''}"
                      f"{f', bilinmeyen anahtar {unknown}' if unknown else ''} | {secs:.0f} sn | tier {data.get('service_tier')}"
                      f" | in {usage['input_tokens']} (önbellek {usage['cached_tokens']}) out {usage['output_tokens']}"
                      f" (düşünme {usage['reasoning_tokens']}) | ${cost:.4f}{' (önbellekten, ödenmedi)' if cached else ''}",
                      flush=True)
    print(f"{name} {effort}: bu çalıştırmanın maliyeti ${total:.4f}")


def estimate(cfg, work: Path, name: str, tier: str | None, prompt: str | None, rules: str | None, version: str,
             think: int = 4000, per_sense: int = 60) -> float:
    """Rough cost: ~4 characters a token; the system message read from the cache after the first call; output = a
    thinking allowance per call + per_sense tokens per sense (most senses get no fix)."""
    m = model_cfg(cfg, name, tier)
    batches = sorted((work / "batches").glob("batch_*.txt"))
    senses = len(json.loads((work / "entries.json").read_text(encoding="utf-8")))
    if prompt:
        sys_len = len(prompt_messages(prompt, "")[0])
    else:
        sys_len = len(INSTRUCTIONS_BY_VERSION[version] + Path(rules).read_text(encoding="utf-8"))
    sys_tok = sys_len // 4
    user_tok = sum(len(b.read_text(encoding="utf-8")) for b in batches) // 4
    n = len(batches)
    usage = dict(input_tokens=sys_tok * n + user_tok, cached_tokens=sys_tok * max(n - 1, 0),
                 output_tokens=think * n + per_sense * senses)
    cost = cost_of(m, usage)
    print(f"{name} ({m['model']}, {m['tier']}): {n} çağrı, {senses} anlam | girdi ~{usage['input_tokens']:,} token "
          f"(önbellekten ~{usage['cached_tokens']:,}), çıktı ~{usage['output_tokens']:,} → ~${cost:.2f}")
    return cost


def costs() -> None:
    db = open_db()
    rows = db.execute("""SELECT model, effort, tier, work, count(*), sum(input_tokens), sum(cached_tokens),
                         sum(output_tokens), sum(reasoning_tokens), sum(cost_usd), avg(seconds)
                         FROM calls WHERE ok=1 GROUP BY 1,2,3,4 ORDER BY 4,1,2""").fetchall()
    for r in rows:
        print(f"{r[3]} | {r[0]} {r[1]} {r[2]} | {r[4]} çağrı | in {r[5]} (önbellek {r[6]}) out {r[7]} "
              f"(düşünme {r[8]}) | ${r[9]:.4f} | ort. {r[10]:.0f} sn")
    print(f"toplam ${sum(r[9] for r in rows):.4f}; hatalı çağrı {db.execute('SELECT count(*) FROM calls WHERE ok=0').fetchone()[0]}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("work", nargs="?")
    ap.add_argument("--rules")
    ap.add_argument("--model", choices=["sol", "astra", "luna"])
    ap.add_argument("--prompt", help="prompts/<name>.<version>.md as the whole prompt, e.g. dictionary_review.v1 "
                    "(no --rules)")
    ap.add_argument("--patient", action="store_true", help="flex: wait without limit, never switch tier (decision 95)")
    ap.add_argument("--max-cost", type=float, help="no new call once this run has spent this many dollars")
    ap.add_argument("--estimate-only", action="store_true", help="print the cost estimate and stop")
    ap.add_argument("--schema", default="review", choices=["review", "followup", "final", "sense"],
                    help="followup: decisions on listed items (prompts/dictionary_followup, decision 100)")
    ap.add_argument("--notes-from", metavar="RESULTS_DIR", help="with --prompt: the fixes in WORK/RESULTS_DIR go to the "
                    "model as the junior editor's notes, and it judges each (decision 98)")
    ap.add_argument("--effort", default="medium", choices=["none", "low", "medium", "high", "xhigh"])
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--max-output", type=int, default=32000)
    ap.add_argument("--batches", default="", help="comma-separated batch names (default: all)")
    ap.add_argument("--instructions", default="v4", choices=sorted(INSTRUCTIONS_BY_VERSION))
    ap.add_argument("--tag", default="", help="suffix of the results folder, e.g. _v2")
    ap.add_argument("--verify", metavar="RESULTS_DIR", help="verify the proposals in WORK/RESULTS_DIR instead of reviewing "
                    "(with --instructions v2 or v3)")
    ap.add_argument("--tier", choices=["flex", "default", "priority"], help="default: config.yaml → azure_review")
    ap.add_argument("--ping", nargs="*", metavar="MODEL")
    ap.add_argument("--costs", action="store_true")
    a = ap.parse_args()
    config = load_config()
    if a.ping is not None:
        ping(config, a.ping or ["sol", "astra"], a.tier)
    elif a.costs:
        costs()
    else:
        if not (a.work and a.model and (a.rules or a.prompt)):
            ap.error("work, --model and --rules or --prompt are required")
        if a.estimate_only:
            estimate(config, Path(a.work), a.model, a.tier, a.prompt, a.rules, a.instructions)
        else:
            review(config, Path(a.work), Path(a.rules) if a.rules else None, a.model, a.effort, a.workers, a.max_output,
                   [b for b in a.batches.split(",") if b], a.tier, a.instructions, a.tag, a.verify, a.prompt,
                   a.patient, a.max_cost, a.notes_from, a.schema)
