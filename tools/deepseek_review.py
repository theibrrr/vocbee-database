"""Report-only review of the finished content.db with one DeepSeek model (decision 73).

Every sense of every target language (definition, example, gender, CEFR, all native translations) is sent in
batches of whole words to `providers.reviewer` (deepseek-v4-pro, thinking). The model lists the problems it finds;
NOTHING is changed. The list goes to a CSV for a human editor.

  python tools/deepseek_review.py --pilot 200 --estimate-only
  python tools/deepseek_review.py --pilot 200 --yes
  python tools/deepseek_review.py --estimate-only                 # all senses

LLM calls (request, response, tokens, cost) are logged to build/deepseek_review.db, never to the pipeline DBs.
The gateway cache makes a rerun of the same batch free. Refuses to run in DeepSeek peak hours unless --allow-peak.
"""

from __future__ import annotations

import argparse
import csv
import json
import random
import sys
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from wabeely.config import load_config  # noqa: E402
from wabeely.db import connect  # noqa: E402
from wabeely.llm import LLMError, LLMGateway  # noqa: E402
from wabeely.llm.prompts import load_prompt  # noqa: E402
from wabeely.llm.providers import HttpChatProvider, provider_spec  # noqa: E402
from wabeely.llm.schemas import schema_for  # noqa: E402

PROMPT = "content_review"
LANG_ORDER = ["en", "tr", "de", "es", "fr"]
CHARS_PER_TOKEN = 3.85        # measured on 20k DeepSeek calls of this project (2026-10-22)
EUR_PER_USD = 0.86


def load_entries(content_db: Path) -> list[dict]:
    import sqlite3
    c = sqlite3.connect(f"file:{content_db}?mode=ro", uri=True)
    trans: dict[int, dict[str, list[str]]] = defaultdict(dict)
    for sid, nat, text in c.execute("SELECT sense_id, native_lang, text FROM translations ORDER BY sense_id, native_lang, rank"):
        trans[sid].setdefault(nat, []).append(text)
    out = []
    q = """SELECT s.sense_id, w.word_id, w.lang, w.lemma, s.pos, s.cefr, s.game_eligible, s.grammar, c.gloss_en,
                  (SELECT text FROM definitions d WHERE d.sense_id = s.sense_id AND d.lang = w.lang),
                  (SELECT text FROM examples e WHERE e.sense_id = s.sense_id AND e.lang = w.lang ORDER BY rank LIMIT 1)
           FROM senses s JOIN words w USING(word_id) LEFT JOIN concepts c USING(concept_id)
           ORDER BY w.lang, w.word_id, s.sense_id"""
    for sid, wid, lang, lemma, pos, cefr, game, grammar, gloss, definition, example in c.execute(q):
        e = {"id": sid, "word": lemma, "pos": pos, "cefr": cefr, "game": bool(game)}
        gender = (json.loads(grammar) if grammar else {}).get("gender")
        if gender:
            e["gender"] = gender
        e.update(gloss=gloss or "", definition=definition or "", example=example or "",
                 translations={n: trans[sid][n] for n in LANG_ORDER if n in trans[sid]})
        out.append({"lang": lang, "word_id": wid, "entry": e})
    c.close()
    return out


def pick_pilot(rows: list[dict], n: int, seed: int, unit: str = "senses") -> list[dict]:
    """About n senses (unit "senses") or exactly n words (unit "words"), an equal share per target language,
    whole words in random order."""
    rng = random.Random(seed)
    by_lang: dict[str, dict[int, list[dict]]] = defaultdict(lambda: defaultdict(list))
    for r in rows:
        by_lang[r["lang"]][r["word_id"]].append(r)
    share = -(-n // len(by_lang))
    picked = []
    for lang in sorted(by_lang):
        words = sorted(by_lang[lang])
        rng.shuffle(words)
        got = 0
        for wid in words:
            if got >= share:
                break
            picked += by_lang[lang][wid]
            got += len(by_lang[lang][wid]) if unit == "senses" else 1
    return picked


def make_batches(rows: list[dict], size: int) -> list[dict]:
    """Whole words per batch (siblings together), one target language per batch."""
    batches = []
    by_lang: dict[str, dict[int, list[dict]]] = defaultdict(lambda: defaultdict(list))
    for r in rows:
        by_lang[r["lang"]][r["word_id"]].append(r)
    for lang in sorted(by_lang):
        cur: list[dict] = []
        for wid in sorted(by_lang[lang]):
            senses = by_lang[lang][wid]
            if cur and len(cur) + len(senses) > size:
                batches.append({"lang": lang, "rows": cur})
                cur = []
            cur += senses
        if cur:
            batches.append({"lang": lang, "rows": cur})
    for i, b in enumerate(batches, 1):
        b["no"] = i
    return batches


def variables(batch: dict) -> dict:
    natives = [n for n in LANG_ORDER if any(n in r["entry"]["translations"] for r in batch["rows"])]
    lines = ",\n ".join(json.dumps(r["entry"], ensure_ascii=False) for r in batch["rows"])
    return {"target": batch["lang"], "natives": ", ".join(natives), "count": str(len(batch["rows"])),
            "entries": f"[{lines}]"}


def reviewer_spec(cfg, role: str, effort: str | None):
    """providers.<role> (reviewer = v4-pro, reviewer_flash = flash); --effort overrides reasoning_effort."""
    spec = provider_spec(cfg, role)
    if effort:
        spec.params = {**spec.params, "reasoning_effort": effort}
    return spec


def estimate(cfg, spec, batches: list[dict], out_per_entry: float, version: str) -> None:
    prompt = load_prompt(cfg.path("prompts_dir"), PROMPT, version)
    system = prompt.render({"target": "", "natives": "", "count": "", "entries": ""})[0]["content"]
    system += json.dumps(schema_for(PROMPT, version))
    sys_tok = len(system) / CHARS_PER_TOKEN
    n = sum(len(b["rows"]) for b in batches)
    user_tok = sum(len(json.dumps(variables(b), ensure_ascii=False)) for b in batches) / CHARS_PER_TOKEN + 30 * len(batches)
    out_tok = n * out_per_entry
    p = spec.pricing
    usd = (len(batches) * sys_tok * p.cached_input + user_tok * p.input + out_tok * p.output) / 1e6
    off = usd * (p.offpeak_discount or 1)
    print(f"{spec.model} ({spec.params.get('reasoning_effort', '-')}): {n} anlam, {len(batches)} çağrı. Sistem mesajı ~{sys_tok:,.0f} token (önbellekten), "
          f"giriş ~{user_tok / 1e6:.2f}M token, çıkış (düşünme dahil, varsayım {out_per_entry:.0f}/anlam) ~{out_tok / 1e6:.2f}M token")
    print(f"Tahmin: indirimli ${off:.2f} (≈ €{off * EUR_PER_USD:.2f}), yoğun saat ${usd:.2f}")


def current_value(e: dict, field: str) -> str:
    if field.startswith("translation_"):
        return " | ".join(e["translations"].get(field.split("_", 1)[1], []))
    if field == "sense":
        return e["gloss"]
    if field == "game":
        return str(e["game"]).lower()
    return str(e.get(field, ""))


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pilot", type=int, help="about N senses, equal share per target language")
    ap.add_argument("--pilot-words", type=int, help="exactly N words, equal share per target language")
    ap.add_argument("--seed", type=int, default=73)
    ap.add_argument("--version", help="content_review prompt version (default: config.yaml → prompts)")
    ap.add_argument("--langs", help="only these target languages, e.g. de,tr")
    ap.add_argument("--role", default="reviewer", help="config providers.<role>: reviewer | reviewer_flash")
    ap.add_argument("--effort", choices=["low", "high", "max"], help="override reasoning_effort")
    ap.add_argument("--batch", type=int, default=20, help="senses per call (whole words)")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--out-per-entry", type=float, default=1000,
                    help="estimate: output tokens per sense incl. thinking (pilot 2026-10-22, v4-pro high: ~995)")
    ap.add_argument("--name", help="output name (default pilot<N> or full)")
    ap.add_argument("--db", default="build/deepseek_review.db")
    ap.add_argument("--estimate-only", action="store_true")
    ap.add_argument("--yes", action="store_true")
    ap.add_argument("--allow-peak", action="store_true")
    a = ap.parse_args()

    cfg = load_config()
    rows = load_entries(cfg.path("content_db"))
    if a.langs:
        rows = [r for r in rows if r["lang"] in a.langs.split(",")]
    if a.pilot:
        rows = pick_pilot(rows, a.pilot, a.seed)
    elif a.pilot_words:
        rows = pick_pilot(rows, a.pilot_words, a.seed, unit="words")
    version = a.version or cfg.raw["prompts"][PROMPT]
    batches = make_batches(rows, a.batch)
    spec = reviewer_spec(cfg, a.role, a.effort)
    estimate(cfg, spec, batches, a.out_per_entry, version)
    if a.estimate_only:
        return
    if spec.pricing.is_peak(datetime.now(timezone.utc)) and not a.allow_peak:
        sys.exit("DeepSeek yoğun saatlerinde (01–04, 06–10 UTC, hafta içi). Durduruldu; --allow-peak ile zorlanabilir.")
    if not a.yes and input("Çalıştırılsın mı? [e/H] ").strip().lower() not in ("e", "evet", "y", "yes"):
        return

    name = a.name or (f"pilot{a.pilot}" if a.pilot else f"pilot{a.pilot_words}w" if a.pilot_words else "full")
    conn = connect(ROOT / a.db)
    gw = LLMGateway(cfg, conn, providers={a.role: HttpChatProvider(spec)})
    by_id = {r["entry"]["id"]: r for r in rows}
    issues, failed, stray = [], [], 0
    done = 0

    def run(b):
        return b, gw.call(a.role, PROMPT, variables(b), stage="review", entity="batch", entity_id=b["no"],
                          version=version)

    with ThreadPoolExecutor(max_workers=a.workers) as ex:
        futs = [ex.submit(run, b) for b in batches]
        for f in as_completed(futs):
            try:
                b, out = f.result()
            except LLMError as e:
                failed.append(str(e))
                continue
            ids = {r["entry"]["id"] for r in b["rows"]}
            for it in out["issues"]:
                if it["id"] not in ids:
                    stray += 1
                    continue
                issues.append({**it, "lang": b["lang"], "batch": b["no"]})
            done += 1
            print(f"  parti {done}/{len(batches)} ({b['lang']}): {len(out['issues'])} bulgu · ${gw.totals.cost_usd:.3f}", flush=True)

    out_dir = ROOT / "reports" / "deepseek_review"
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"{name}.csv"
    cols = ["sense_id", "lang", "word", "pos", "cefr", "field", "severity", "confidence", "current", "problem",
            "suggestion", "gloss", "definition", "example", "translations", "verdict", "note"]
    issues.sort(key=lambda i: (i["lang"], by_id[i["id"]]["word_id"], i["id"], i["field"]))
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")    # Turkish Excel opens ';' directly
        w.writerow(cols)
        for i in issues:
            e = by_id[i["id"]]["entry"]
            w.writerow([e["id"], i["lang"], e["word"], e["pos"], e["cefr"], i["field"], i["severity"], i["confidence"],
                        current_value(e, i["field"]), i["problem"], i["suggestion"], e["gloss"], e["definition"],
                        e["example"], " ; ".join(f"{k}: {' | '.join(v)}" for k, v in e["translations"].items()), "", ""])

    t = gw.totals
    print(f"\n{len(rows)} anlam, {len(batches)} parti: {len(issues)} bulgu "
          f"({len({i['id'] for i in issues})} anlam), {len(failed)} başarısız parti, {stray} yabancı id atlandı")
    print(f"Çağrı {t.calls}, yerel önbellekten {t.cache_hits}; bu çalıştırmanın maliyeti ${t.cost_usd:.4f}")
    print(f"Liste: {path.relative_to(ROOT)}")
    for e in failed:
        print("  HATA:", e[:300])


if __name__ == "__main__":
    main()
