"""Native definition + example pilot (decision 91). PAID (`run` without --estimate-only): only with the user's approval.

    python tools/native_pilot.py select native_work/pilot --per-lang 100 --seed 91
    python tools/native_pilot.py run native_work/pilot --model sol --effort medium --estimate-only
    python tools/native_pilot.py run native_work/pilot --model luna --effort medium --yes
    python tools/native_pilot.py report native_work/pilot

select  N random words per target (one random sense each) from the pipeline DBs: content done, active word, every
        native equivalent present; the worked-example words of prompts/native_content.v1.md are left out.
        Writes WORK/items.json and WORK/batches/batch_<target>_NNN.txt (--size senses per call).
run     Azure Responses API through tools/review/azure_review.py (flex, prompt cache key, build/azure_review.db: a
        request already answered is not paid again). Every answer goes through the free checks of wabeely/native.py;
        records that fail are sent back once with their problems. Results: WORK/results_<model>_<effort>/.
        Nothing is written to the pipeline DBs.
report  Per model: check failures, flags, cost; WORK/review/<target>.md for Claude's review: every flagged or failing
        record of any model plus the same random --sample share of the rest, all models side by side.
        If WORK/claude_verdicts.jsonl exists, error rates per model are counted from it.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import re
import sqlite3
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools" / "review"))
import azure_review as az  # noqa: E402

from wabeely import native  # noqa: E402
from wabeely.config import load_config  # noqa: E402
from wabeely.export_multi import ACTIVE, LEVELS, target_config  # noqa: E402
from wabeely.lang import load_language  # noqa: E402
from wabeely.llm.prompts import load_prompt  # noqa: E402
from wabeely.stages.content import example_length_for  # noqa: E402

PROMPT_NAME = "native_content"   # version: config.yaml → prompts.native_content, or run --prompt
EXCLUDE = {("en", "ladder"), ("de", "doch"), ("es", "tomar el pelo")}   # the prompt's worked examples
FLAGS = ["", "grammar", "idiom", "ambiguous"]
# output tokens per native text pair and reasoning tokens per call, for --estimate-only (rough; the pilot measures)
EST_OUT_PER_NATIVE = 95
EST_REASONING = {"none": 0, "low": 800, "medium": 2500, "high": 6000, "xhigh": 10000}

SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["entries"],
    "properties": {"entries": {"type": "array", "items": {
        "type": "object", "additionalProperties": False, "required": ["key", "natives"],
        "properties": {
            "key": {"type": "string"},
            "natives": {"type": "array", "items": {
                "type": "object", "additionalProperties": False,
                "required": ["lang", "definition", "example", "form_used", "flag", "reason"],
                "properties": {
                    "lang": {"type": "string", "enum": ["en", "tr", "de", "es", "fr"]},
                    "definition": {"type": "string"}, "example": {"type": "string"},
                    "form_used": {"type": "string"}, "flag": {"type": "string", "enum": FLAGS},
                    "reason": {"type": "string"}}}}}}}},
}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


# ── select ────────────────────────────────────────────────────────────────────────────────────────────────

def entry_text(it: dict) -> str:
    lines = [f"[{it['lemma']}:{it['sense_key']}] {it['lemma']} ({it['pos']}, {it['cefr']})",
             f"gloss_en: {it['gloss_en']}",
             f"definition ({it['target']}): {it['definition']}",
             f"example ({it['target']}): {it['example']}"]
    if it.get("other_senses"):   # v3 (decision 93): like content_generate, the senses not to describe
        lines.append("other senses (do not describe these): " + "; ".join(it["other_senses"]))
    for n, trs in it["natives"].items():
        lines.append(f"{n}: {trs[0]}" + (f" | alternatives: {', '.join(trs[1:])}" if len(trs) > 1 else ""))
    return "\n".join(lines)


def select(cfg, work: Path, per_lang: int, seed: int, size: int) -> None:
    rnd = random.Random(seed)
    items: dict[str, dict] = {}
    (work / "batches").mkdir(parents=True, exist_ok=True)
    for old in (work / "batches").glob("*.txt"):
        old.unlink()
    for target, tc in cfg.raw["export"]["targets"].items():
        cfg_t = target_config(cfg, target)
        natives = list(tc.get("natives") or cfg_t.native_langs)
        levels = list(tc.get("levels") or LEVELS)
        c = sqlite3.connect(f"file:{Path(cfg_t.path('pipeline_db')).as_posix()}?mode=ro", uri=True)
        c.row_factory = sqlite3.Row
        rows = c.execute(f"""
            SELECT s.sense_id, s.word_id, s.sense_key, s.pos, s.cefr, w.lemma, co.gloss_en,
                   (SELECT text FROM definitions d WHERE d.sense_id=s.sense_id AND d.lang=w.lang) AS definition,
                   (SELECT text FROM examples e WHERE e.sense_id=s.sense_id AND e.lang=w.lang ORDER BY example_id) AS example
            FROM senses s JOIN words w USING(word_id) JOIN concepts co ON co.concept_id=s.concept_id
            JOIN stage_status st ON st.entity='sense' AND st.entity_id=s.sense_id AND st.stage='content' AND st.status='done'
            WHERE w.lang=? AND {ACTIVE} ORDER BY s.sense_id""", (target,)).fetchall()
        by_word: dict[int, list] = {}
        siblings: dict[int, list] = {}
        for r in rows:
            siblings.setdefault(r["word_id"], []).append(r)
            if r["cefr"] not in levels or not r["definition"] or not r["example"] or (target, r["lemma"]) in EXCLUDE:
                continue
            trs = {n: native.native_translations(c, r["sense_id"], n) for n in natives}
            if all(trs.values()):
                by_word.setdefault(r["word_id"], []).append((r, trs))
        words = sorted(by_word)
        picked = []
        for wid in rnd.sample(words, min(per_lang, len(words))):
            r, trs = rnd.choice(by_word[wid])
            key = f"{target}/{r['lemma']}:{r['sense_key']}"
            others = [f"{o['sense_key']} — {o['gloss_en']}" for o in siblings.get(wid, []) if o["sense_id"] != r["sense_id"]]
            items[key] = dict(target=target, sense_id=r["sense_id"], lemma=r["lemma"], sense_key=r["sense_key"],
                              pos=r["pos"], cefr=r["cefr"], gloss_en=r["gloss_en"], definition=r["definition"],
                              example=r["example"], natives=trs, other_senses=others)
            picked.append(key)
        c.close()
        picked.sort()
        for i in range(0, len(picked), size):
            text = "\n\n".join(entry_text(items[k]) for k in picked[i:i + size])
            (work / "batches" / f"batch_{target}_{i // size + 1:03d}.txt").write_text(text + "\n", encoding="utf-8")
        lv = {lv: sum(items[k]["cefr"] == lv for k in picked) for lv in levels}
        print(f"{target}: {len(picked)} anlam ({len(words)} uygun kelimeden) | seviyeler {lv}")
    (work / "items.json").write_text(json.dumps(items, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(items)} anlam, {len(list((work / 'batches').glob('*.txt')))} parti → {work}")


# ── run ───────────────────────────────────────────────────────────────────────────────────────────────────

def messages(user: str, version: str = "v1") -> tuple[str, str]:
    msgs = load_prompt(ROOT / "prompts", PROMPT_NAME, version).render({"batch": user})
    return next(m["content"] for m in msgs if m["role"] == "system"), next(m["content"] for m in msgs if m["role"] == "user")


def check_record(it: dict, lang: str, out: dict | None) -> list[str]:
    if out is None:
        return ["missing in the answer"]
    prof = load_language(lang)
    trs = it["natives"][lang]
    d = native.tidy(out.get("definition", ""), lang)
    return (native.check_native_definition(d, native=prof, pos=it["pos"], translations=trs, target_lemma=it["lemma"],
                                           target_definition=it["definition"])
            + native.check_native_example(out.get("example", ""), native=prof, translations=trs,
                                          target_example=it["example"], form_used=out.get("form_used"),
                                          length=example_length_for(prof)))


def by_key(result: dict, target: str) -> dict[tuple[str, str], dict]:
    out = {}
    for e in result.get("entries") or []:
        for nt in e.get("natives") or []:
            out[(f"{target}/{e.get('key', '')}", nt.get("lang"))] = nt
    return out


def estimate(m: dict, jobs: list[tuple[str, str, str]], effort: str, n_natives: int = 4) -> tuple[float, dict]:
    tot = {"input": 0, "cached": 0, "output": 0}
    cost = 0.0
    for i, (_, system, user) in enumerate(jobs):
        sys_t, user_t = len(system) // 3.5, len(user) // 3.5
        senses = user.count("\n[") + 1
        out_t = senses * n_natives * EST_OUT_PER_NATIVE + EST_REASONING[effort]
        cached = 0 if i == 0 else sys_t
        u = dict(input_tokens=int(sys_t + user_t), cached_tokens=int(cached), output_tokens=int(out_t))
        cost += az.cost_of(m, u)
        tot["input"] += u["input_tokens"]
        tot["cached"] += u["cached_tokens"]
        tot["output"] += u["output_tokens"]
    return cost, tot


def call_batches(m, name, effort, work, jobs, max_out, workers, label):
    """jobs: (batch name, system, user). Returns {batch: (result dict, usage, cost, from_cache)}."""
    db = az.open_db()
    prepared = []
    for bname, system, user in jobs:
        body = az.build_body(m, system, user, effort, max_out, SCHEMA, "native")
        h = hashlib.sha256(json.dumps(body, sort_keys=True).encode("utf-8")).hexdigest()
        row = db.execute("SELECT response FROM calls WHERE req_hash=? AND ok=1 ORDER BY id DESC LIMIT 1", (h,)).fetchone()
        prepared.append((bname, body, h, json.loads(row[0]) if row else None))

    def one(job):
        bname, body, h, cached = job
        if cached is not None:
            return job, cached, 0.0, None
        try:
            data, secs = az.call(m, body)
            return job, data, secs, None
        except az.CallError as e:
            return job, None, 0.0, str(e)

    out = {}
    first = [j for j in prepared if j[3] is None][:1]      # writes the prompt cache before the parallel calls
    groups = [first, [j for j in prepared if not any(j is f for f in first)]]
    with ThreadPoolExecutor(max_workers=workers) as ex:
        for group in groups:
            for fut in as_completed([ex.submit(one, j) for j in group]):
                (bname, body, h, cached), data, secs, err = fut.result()
                if err:
                    db.execute("INSERT INTO calls (created_at, model, effort, tier, work, batch, req_hash, ok, error) "
                               "VALUES (?,?,?,?,?,?,?,0,?)", (_now(), name, effort, m.get("tier"), str(work), bname, h, err))
                    db.commit()
                    print(f"  {bname}: HATA {err[:200]}", flush=True)
                    continue
                try:
                    text, usage = az.parse(data)
                    result = json.loads(text)
                except (az.CallError, json.JSONDecodeError) as e:
                    print(f"  {bname}: yanıt okunamadı: {e}", flush=True)
                    continue
                cost = az.cost_of(m, usage)
                if cached is None:
                    db.execute("INSERT INTO calls (created_at, model, effort, tier, work, batch, req_hash, ok, response, "
                               "service_tier, seconds, input_tokens, cached_tokens, output_tokens, reasoning_tokens, cost_usd) "
                               "VALUES (?,?,?,?,?,?,?,1,?,?,?,?,?,?,?,?)",
                               (_now(), name, effort, m.get("tier"), str(work), bname, h, json.dumps(data, ensure_ascii=False),
                                data.get("service_tier"), secs, usage["input_tokens"], usage["cached_tokens"],
                                usage["output_tokens"], usage["reasoning_tokens"], cost))
                    db.commit()
                out[bname] = (result, usage, 0.0 if cached else cost, cached is not None)
                print(f"  {label} {bname}: {secs:.0f} sn | tier {data.get('service_tier')} | in {usage['input_tokens']} "
                      f"(önbellek {usage['cached_tokens']}) out {usage['output_tokens']} (düşünme {usage['reasoning_tokens']}) "
                      f"| ${cost:.4f}{' (önbellekten, ödenmedi)' if cached else ''}", flush=True)
    return out


def run(cfg, work: Path, name: str, effort: str, tier: str | None, workers: int, max_out: int, max_cost: float,
        estimate_only: bool, yes: bool, prompt: str | None = None) -> int:
    m = az.model_cfg(cfg, name, tier)
    version = prompt or cfg.raw["prompts"][PROMPT_NAME]
    items = json.loads((work / "items.json").read_text(encoding="utf-8"))
    jobs = []
    for bf in sorted((work / "batches").glob("batch_*.txt")):
        system, user = messages(bf.read_text(encoding="utf-8"), version)
        jobs.append((bf.stem, system, user))
    cost, tot = estimate(m, jobs, effort)
    n_rec = sum(len(it["natives"]) for it in items.values())
    print(f"{name} ({m['model']}, {effort}, {m['tier']}, prompt {version}): {len(jobs)} çağrı, {len(items)} anlam, {n_rec} kayıt")
    print(f"  tahmin: girdi ~{tot['input']:,} token (önbellekten ~{tot['cached']:,}), çıktı ~{tot['output']:,} "
          f"(düşünme payı {EST_REASONING[effort]}/çağrı) → ~${cost:.2f}; tekrar turu dahil ~${cost * 1.15:.2f}")
    if estimate_only:
        return 0
    if not yes:
        print("Ücretli çalıştırma: --yes ile onayla.")
        return 2
    out_dir = work / (f"results_{name}_{effort}" if version == "v1" else f"results_{name}_{effort}_{version}")
    out_dir.mkdir(exist_ok=True)
    res = call_batches(m, name, effort, work, jobs, max_out, workers, "1. tur")
    spent = sum(r[2] for r in res.values())
    records = {}
    for bname, _, user in jobs:     # every record of every batch: a failed call leaves them "missing" for the retry
        target = bname.split("_")[1]
        got = by_key(res[bname][0], target) if bname in res else {}
        for k in re.findall(r"^\[(.+?)\] ", user, re.MULTILINE):
            key = f"{target}/{k}"
            for lang in items[key]["natives"]:
                o = got.get((key, lang))
                records[f"{key}#{lang}"] = dict(key=key, lang=lang, out=o, problems=check_record(items[key], lang, o),
                                                attempt=1)
    # one retry round: the failing records with their problems
    fail = [r for r in records.values() if r["problems"]]
    print(f"1. tur: {len(records)} kayıt, kontrolden geçemeyen {len(fail)} | ${spent:.4f}")
    if fail and spent < max_cost:
        retry_jobs = []
        by_t: dict[str, dict[str, list]] = {}
        for r in fail:
            by_t.setdefault(items[r["key"]]["target"], {}).setdefault(r["key"], []).append(r)
        for target, ks in sorted(by_t.items()):
            keys = sorted(ks)
            for i in range(0, len(keys), 20):
                parts = []
                for k in keys[i:i + 20]:
                    it = dict(items[k])
                    it["natives"] = {r["lang"]: it["natives"][r["lang"]] for r in ks[k]}
                    notes = "\n".join(f"previous {r['lang']} answer: {json.dumps(r['out'], ensure_ascii=False)}\n"
                                      f"problems: {'; '.join(r['problems'])}" for r in ks[k])
                    parts.append(entry_text(it) + "\n" + notes + "\nWrite these native languages again, fixing the problems.")
                system, user = messages("\n\n".join(parts), version)
                retry_jobs.append((f"retry_{target}_{i // 20 + 1:03d}", system, user))
        rres = call_batches(m, name, effort, work, retry_jobs, max_out, workers, "tekrar")
        spent += sum(r[2] for r in rres.values())
        for bname, (result, usage, c, cached) in rres.items():
            got = by_key(result, bname.split("_")[1])
            for (key, lang), o in got.items():
                r = records.get(f"{key}#{lang}")
                if r and r["problems"]:
                    r.update(out=o, problems=check_record(items[key], lang, o), attempt=2, first_problems=r["problems"])
    for r in records.values():
        o = r["out"] or {}
        r["flag"] = o.get("flag") or ("unverifiable" if native.unverifiable(items[r["key"]]["natives"][r["lang"]], r["lang"])
                                      else "")
    (out_dir / "records.json").write_text(json.dumps(records, ensure_ascii=False, indent=1), encoding="utf-8")
    left = sum(bool(r["problems"]) for r in records.values())
    print(f"{name} {effort}: {len(records)} kayıt; tekrar sonrası kontrolden geçemeyen {left}; "
          f"işaretli {sum(bool(r['flag']) for r in records.values())}; bu çalıştırmanın maliyeti ${spent:.4f}")
    return 0


# ── report ────────────────────────────────────────────────────────────────────────────────────────────────

def report(work: Path, sample: float, seed: int) -> int:
    items = json.loads((work / "items.json").read_text(encoding="utf-8"))
    runs = {d.name[len("results_"):]: json.loads((d / "records.json").read_text(encoding="utf-8"))
            for d in sorted(work.glob("results_*")) if (d / "records.json").exists()}
    if not runs:
        print("Sonuç yok.")
        return 2
    db = az.open_db()
    verdicts = {}
    vp = work / "claude_verdicts.jsonl"
    if vp.exists():
        for ln in vp.read_text(encoding="utf-8").splitlines():
            if ln.strip():
                v = json.loads(ln)
                verdicts[(v["run"], v["record"])] = v
    for run_name, recs in runs.items():
        model, effort = run_name.split("_")[0], run_name.split("_")[1]
        cost, n_calls = db.execute("SELECT coalesce(sum(cost_usd),0), count(*) FROM calls WHERE ok=1 AND work=? AND model=? "
                                   "AND effort=?", (str(work), model, effort)).fetchone()
        flags: dict[str, int] = {}
        for r in recs.values():
            if r["flag"]:
                flags[r["flag"]] = flags.get(r["flag"], 0) + 1
        bad = sum(bool(r["problems"]) for r in recs.values())
        retried = sum(r["attempt"] == 2 for r in recs.values())
        print(f"{run_name}: {len(recs)} kayıt | tekrar gönderilen {retried}, sonunda geçemeyen {bad} | işaret {flags} | "
              f"{n_calls} çağrı, ${cost:.4f} (kayıt başına ${cost / max(len(recs), 1):.5f})")
        vs = [v for (rn, _), v in verdicts.items() if rn == run_name]
        if vs:
            cnt: dict[str, int] = {}
            for v in vs:
                cnt[v["verdict"]] = cnt.get(v["verdict"], 0) + 1
            print(f"   Claude: {len(vs)} kayıt okundu → {cnt}")
    # the Claude review file: flagged / failing in any run + the same random share of the rest
    all_recs = sorted({k for recs in runs.values() for k in recs})
    hot = {k for recs in runs.values() for k, r in recs.items() if r["flag"] or r["problems"]}
    rnd = random.Random(seed)
    rest = [k for k in all_recs if k not in hot]
    picked = hot | set(rnd.sample(rest, round(len(rest) * sample)))
    out = work / "review"
    out.mkdir(exist_ok=True)
    for target in sorted({it["target"] for it in items.values()}):
        lines = [f"# Ana dil pilotu — hedef {target}", "",
                 "Her kayıt: kaynak, sonra her modelin tanımı / örneği. [!] = model işareti ya da kontrol sorunu.", ""]
        for k in sorted(x for x in picked if items[x.split("#")[0]]["target"] == target):
            key, lang = k.split("#")
            it = items[key]
            lines += [f"## {k}  ({it['pos']}, {it['cefr']}){'  — işaretli/sorunlu' if k in hot else '  — rastgele'}",
                      f"- {target} tanım: {it['definition']}", f"- {target} örnek: {it['example']}",
                      f"- gloss_en: {it['gloss_en']}", f"- {lang} karşılıklar: {', '.join(it['natives'][lang])}"]
            for run_name, recs in runs.items():
                r = recs.get(k)
                if not r:
                    continue
                o = r["out"] or {}
                note = (f" [!] {r['flag']}: {o.get('reason', '')}" if r["flag"] else "") + \
                       (f" [!] kontrol: {'; '.join(r['problems'])}" if r["problems"] else "")
                lines += [f"- **{run_name}** tanım: {o.get('definition', '')}",
                          f"  örnek: {o.get('example', '')} (form_used: {o.get('form_used', '')}){note}"]
            lines.append("")
        (out / f"{target}.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"İnceleme dosyaları: {out} — {len(picked)} kayıt ({len(hot)} işaretli/sorunlu, "
          f"{len(picked) - len(hot)} rastgele %{sample * 100:.0f})")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("select")
    p.add_argument("work")
    p.add_argument("--per-lang", type=int, default=100)
    p.add_argument("--seed", type=int, default=91)
    p.add_argument("--size", type=int, default=20, help="anlam / çağrı")
    p = sub.add_parser("run")
    p.add_argument("work")
    p.add_argument("--model", required=True)
    p.add_argument("--effort", default="medium", choices=list(EST_REASONING))
    p.add_argument("--tier", choices=["flex", "default", "priority"])
    p.add_argument("--workers", type=int, default=4)
    p.add_argument("--max-output", type=int, default=20000)
    p.add_argument("--max-cost", type=float, default=5.0, help="tekrar turuna bu tutardan sonra geçilmez")
    p.add_argument("--estimate-only", action="store_true")
    p.add_argument("--yes", action="store_true")
    p.add_argument("--prompt", help="native_content sürümü (varsayılan: config.yaml)")
    p = sub.add_parser("report")
    p.add_argument("work")
    p.add_argument("--sample", type=float, default=0.10)
    p.add_argument("--seed", type=int, default=91)
    a = ap.parse_args()
    cfg = load_config()
    if a.cmd == "select":
        select(cfg, Path(a.work), a.per_lang, a.seed, a.size)
        return 0
    if a.cmd == "run":
        return run(cfg, Path(a.work), a.model, a.effort, a.tier, a.workers, a.max_output, a.max_cost,
                   a.estimate_only, a.yes, a.prompt)
    return report(Path(a.work), a.sample, a.seed)


if __name__ == "__main__":
    sys.exit(main())
