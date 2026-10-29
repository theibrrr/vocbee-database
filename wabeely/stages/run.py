"""`python -m wabeely run`: word selection (pilot list / stratified / all), cost
estimate + confirmation, stages 2–3."""

from __future__ import annotations

import os
import random
import threading
import traceback
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from wabeely import db
from wabeely.config import Config
from wabeely.llm import BudgetExceeded, LLMGateway
from wabeely.llm.prompts import load_prompt
from wabeely.llm.schemas import schema_for
from wabeely.stages import content as content_stage
from wabeely.stages import senses as senses_stage
from wabeely.stages.common import StageContext, lang_name

TERMINAL_SENSES = ("done", "unsuitable", "no_senses", "review")


# ---------------------------------------------------------------- selection
def load_pilot_words(cfg: Config) -> list[str]:
    """pilot.word_list: one lemma per line ('#' comments allowed)."""
    rel = cfg.raw.get("pilot", {}).get("word_list")
    if not rel:
        raise ValueError("config.yaml → pilot.word_list tanımlı değil")
    path = Path(rel) if Path(rel).is_absolute() else cfg.root / rel
    words = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.split("#", 1)[0].strip()
        if line:
            words.append(line)
    return words


def select_words(cfg: Config, conn, limit: int | None, run_name: str | None = None,
                 pilot: bool = False) -> list[int]:
    """Deterministic selection of words, persisted in run_selection so a re-run
    (after a crash or a prompt fix) works on exactly the same words.
      pilot=True  -> the fixed list in pilot.word_list (same words as pilots 1–2)
      limit=N     -> stratified by source CEFR, must_include first
      neither     -> every word of the target language"""
    lang = cfg.target_lang
    active = ("EXISTS (SELECT 1 FROM lexemes l JOIN lexeme_sources s ON s.lexeme_id=l.lexeme_id "
              "WHERE l.word_id = words.word_id)")
    if pilot:
        # The pilot list file is the truth: a renamed entry (TR pilot 2: birgün → bir gün) must not keep the old
        # word from an earlier selection. Every id ever chosen stays in run_selection (history), but the run
        # works on the words of the current list.
        run_name = run_name or "pilot_list"
        chosen, missing = {}, []
        for lemma in load_pilot_words(cfg):
            r = conn.execute(f"SELECT word_id FROM words WHERE lang=? AND lemma=? AND {active}", (lang, lemma)).fetchone()
            if r:
                chosen[r[0]] = "pilot_list"
            else:
                missing.append(lemma)
        if missing:
            print(f"UYARI: pilot listesindeki {len(missing)} kelime veritabanında yok: {', '.join(missing[:10])}")
        with conn:
            conn.executemany("INSERT OR IGNORE INTO run_selection(run_name, word_id, stratum) VALUES (?,?,?)",
                             [(run_name, wid, st) for wid, st in chosen.items()])
        return sorted(chosen)
    if limit is None:
        return [r[0] for r in conn.execute(
            f"SELECT word_id FROM words WHERE lang=? AND {active} ORDER BY word_id", (lang,))]
    run_name = run_name or f"pilot_{limit}"
    existing = [r[0] for r in conn.execute(
        "SELECT word_id FROM run_selection WHERE run_name=? ORDER BY word_id", (run_name,))]
    if existing:
        return existing

    must = list(cfg.raw.get("pilot", {}).get("must_include", []))
    levels = cfg.cefr_levels
    rng = random.Random(int(cfg.raw["puzzle"]["random_seed"]))
    chosen: dict[int, str] = {}
    for lemma in must:
        r = conn.execute(f"SELECT word_id, source_cefr FROM words WHERE lang=? AND lemma=? AND {active}",
                         (lang, lemma)).fetchone()
        if r:
            chosen[r[0]] = f"must:{r[1]}"
    quota = {lv: limit // len(levels) + (1 if i < limit % len(levels) else 0) for i, lv in enumerate(levels)}
    for lv in levels:
        have = sum(1 for wid in chosen if conn.execute(
            "SELECT source_cefr FROM words WHERE word_id=?", (wid,)).fetchone()[0] == lv)
        pool = [r[0] for r in conn.execute(
            f"SELECT word_id FROM words WHERE lang=? AND source_cefr=? AND {active} ORDER BY word_id", (lang, lv))
            if r[0] not in chosen]
        need = max(quota[lv] - have, 0)
        for wid in rng.sample(pool, min(need, len(pool))):
            chosen[wid] = f"level:{lv}"
    with conn:
        conn.executemany("INSERT OR IGNORE INTO run_selection(run_name, word_id, stratum) VALUES (?,?,?)",
                         [(run_name, wid, st) for wid, st in chosen.items()])
    return sorted(chosen)


# ---------------------------------------------------------------- estimate
OUTPUT_TOKENS = {  # visible JSON output, rough
    "senses_propose": 120, "senses_merge": 160, "senses_vote": 260, "senses_arbiter": 90,
    "translate": 30, "translate_check": 40, "translate_arbiter": 60,
    "content_generate": 70, "content_audit": 110, "content_arbiter": 110,
}


@dataclass
class EstimateLine:
    role: str
    prompt: str
    calls: float
    in_tok: float
    out_tok: float
    usd: float


def _prompt_tokens(cfg: Config, llm: LLMGateway, role: str, name: str) -> int:
    prompt = load_prompt(Path(cfg.path("prompts_dir")), name, llm.prompt_version(name))
    chars = len(prompt.system) + len(prompt.user) + 400  # variables
    if llm.spec(role).json_mode != "json_schema":
        import json
        chars += len(json.dumps(schema_for(name, llm.prompt_version(name)))) + 120
    return chars // 4 + 20


def estimate(cfg: Config, llm: LLMGateway, n_words: int) -> list[EstimateLine]:
    e = cfg.raw.get("estimate", {})
    A, B = cfg.raw.get("pair", ["deepseek", "openai"])
    merge_role = cfg.raw.get("merge_role", "openai")
    spl = float(e.get("senses_per_word", e.get("senses_per_lexeme", 2.0)))
    cands = float(e.get("candidates_per_word", e.get("candidates_per_lexeme", 2.5)))
    natives = len(cfg.native_langs)
    per_lex: dict[tuple[str, str], float] = {}

    def add(role, name, n):
        per_lex[(role, name)] = per_lex.get((role, name), 0.0) + n

    for r in (A, B):
        add(r, "senses_propose", 1)
        add(r, "senses_vote", 1)
        add(r, "translate", spl * natives)
        add(r, "translate_check", spl * natives * float(e.get("translation_disagree_rate", 0.4)))
        gen = spl * 0.5 * (1 + float(e.get("deterministic_retry_rate", 0.2)) + float(e.get("audit_fail_rate", 0.2)))
        add(r, "content_generate", gen)
        add(r, "content_audit", spl * 0.5 * (1 + float(e.get("audit_fail_rate", 0.2))))
    add(merge_role, "senses_merge", float(e.get("merge_call_rate", 0.3)))
    add("arbiter", "senses_arbiter", cands * float(e.get("sense_arbiter_rate", 0.15)))
    add("arbiter", "translate_arbiter", spl * natives * float(e.get("translation_arbiter_rate", 0.1)))
    add("arbiter", "content_arbiter", spl * float(e.get("content_arbiter_rate", 0.05)))

    reasoning = e.get("reasoning_tokens", {})
    lines = []
    for (role, name), n in sorted(per_lex.items()):
        spec = llm.spec(role)
        calls = n * n_words
        in_tok = _prompt_tokens(cfg, llm, role, name)
        out_tok = OUTPUT_TOKENS[name] + int(reasoning.get(role, 0))
        usd = calls * (in_tok * spec.pricing.input + out_tok * spec.pricing.output) / 1e6
        lines.append(EstimateLine(role, name, calls, in_tok, out_tok, usd))
    return lines


def format_estimate(cfg: Config, llm: LLMGateway, n: int) -> str:
    lines = estimate(cfg, llm, n)
    big = sum(l.usd for l in estimate(cfg, llm, 10_000))
    out = [f"Tahmini maliyet — {n} kelime (fiyatlar config.yaml'dan, DeepSeek için yoğun saat tarifesi):",
           f"  {'rol':9} {'model':16} {'prompt':18} {'çağrı':>7} {'in tok':>7} {'out tok':>7} {'USD':>9}"]
    for l in lines:
        out.append(f"  {l.role:9} {llm.spec(l.role).model:16} {l.prompt:18} {l.calls:7.0f} {l.in_tok:7.0f} "
                   f"{l.out_tok:7.0f} {l.usd:9.4f}")
    total = sum(l.usd for l in lines)
    calls = sum(l.calls for l in lines)
    out.append(f"  TOPLAM: ~{calls:.0f} çağrı, ~${total:.2f}   (10.000 kelime için ~${big:.2f})")
    out.append("  Not: gerçek maliyet cevap uzunluğuna, reasoning token'larına ve anlaşmazlık oranına göre değişir;")
    out.append(f"  bütçe sınırı run.max_cost_usd = {cfg.raw.get('run', {}).get('max_cost_usd')}")
    return "\n".join(out)


# ---------------------------------------------------------------- runner
def _parallel(items, fn, workers: int, stop: threading.Event, label: str, on_error):
    done = 0
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = {}
        for it in items:
            futs[ex.submit(_guard, fn, it, stop)] = it
        for f in as_completed(futs):
            done += 1
            err = f.result()
            if err:
                on_error(futs[f], err)
            if done % 10 == 0 or done == len(futs):
                print(f"  {label}: {done}/{len(futs)}", flush=True)


def _guard(fn, item, stop: threading.Event):
    if stop.is_set():
        return "stopped"
    try:
        fn(item)
        return None
    except BudgetExceeded as e:
        stop.set()
        return f"budget: {e}"
    except Exception as e:  # recorded as failed; re-run retries it
        return f"{type(e).__name__}: {e}\n{traceback.format_exc(limit=3)}"


def words_missing_natives(conn, ids: list[int], natives: list[str]) -> list[int]:
    """Words with a 'done' sense that has no primary translation into one of `natives`."""
    if not ids or not natives:
        return []
    q = ",".join("?" * len(natives))
    out = []
    for wid in ids:
        row = conn.execute(
            f"""SELECT 1 FROM senses s JOIN stage_status st ON st.entity='sense' AND st.entity_id=s.sense_id
                AND st.stage='content' AND st.status='done' WHERE s.word_id=? AND
                (SELECT COUNT(DISTINCT t.lang) FROM translations t WHERE t.sense_id=s.sense_id AND t.is_primary=1
                 AND t.lang IN ({q})) < ? LIMIT 1""", (wid, *natives, len(natives))).fetchone()
        if row:
            out.append(wid)
    return out


def reset_words(conn, ids: list[int]) -> None:
    """--redo: forget stage 2–3 results of these words (llm_calls stay as cache;
    changed prompt versions miss the cache and are called again). Concepts stay."""
    if not ids:
        return
    q = ",".join("?" * len(ids))
    sense_ids = [r[0] for r in conn.execute(f"SELECT sense_id FROM senses WHERE word_id IN ({q})", ids)]
    cand_ids = [r[0] for r in conn.execute(f"SELECT candidate_id FROM sense_candidates WHERE word_id IN ({q})", ids)]
    with conn:
        for entity, eids in (("sense", sense_ids), ("candidate", cand_ids), ("word", ids)):
            for i in range(0, len(eids), 500):
                chunk = eids[i:i + 500]
                qq = ",".join("?" * len(chunk))
                conn.execute(f"DELETE FROM comparisons WHERE entity=? AND entity_id IN ({qq})", (entity, *chunk))
                conn.execute(f"DELETE FROM review_queue WHERE entity=? AND entity_id IN ({qq})", (entity, *chunk))
                if entity == "sense":
                    for t in ("definitions", "examples", "translations", "native_content"):
                        conn.execute(f"DELETE FROM {t} WHERE sense_id IN ({qq})", chunk)
                    conn.execute(f"DELETE FROM stage_status WHERE entity='sense' AND entity_id IN ({qq})", chunk)
        conn.execute(f"DELETE FROM senses WHERE word_id IN ({q})", ids)
        conn.execute(f"DELETE FROM sense_candidates WHERE word_id IN ({q})", ids)
        conn.execute(f"UPDATE stage_status SET status='pending', error=NULL WHERE entity='word' AND entity_id IN ({q})", ids)


class RunLocked(RuntimeError):
    pass


class RunLock:
    """One paid `run` per pipeline DB at a time (2026-10-19: a second DE run started two minutes after the first;
    both processes worked on the same words, paid some calls twice and failed 8,874 words on duplicate cache keys).
    An OS file lock next to the DB; the OS releases it when the process ends, even after a crash."""

    def __init__(self, db_path: Path):
        self.path = Path(str(db_path) + ".run.lock")
        self.f = None

    def __enter__(self):
        self.f = open(self.path, "a+")
        try:
            if os.name == "nt":
                import msvcrt  # noqa: PLC0415
                self.f.seek(0)
                msvcrt.locking(self.f.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl  # noqa: PLC0415
                fcntl.flock(self.f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            self.f.close()
            raise RunLocked(f"{self.path.name}: bu veritabanında başka bir `run` zaten çalışıyor") from None
        return self

    def __exit__(self, *exc):
        try:
            if os.name == "nt":
                import msvcrt  # noqa: PLC0415
                self.f.seek(0)
                msvcrt.locking(self.f.fileno(), msvcrt.LK_UNLCK, 1)
        except OSError:
            pass
        self.f.close()
        return False


def run_ai(cfg: Config, *, limit: int | None, yes: bool = False, estimate_only: bool = False,
           providers: dict | None = None, input_fn=input, redo: bool = False, pilot: bool = False) -> int:
    if estimate_only:
        return _run_ai(cfg, limit=limit, yes=yes, estimate_only=True, providers=providers, input_fn=input_fn,
                       redo=redo, pilot=pilot)
    try:
        with RunLock(cfg.path("pipeline_db")):
            return _run_ai(cfg, limit=limit, yes=yes, estimate_only=False, providers=providers, input_fn=input_fn,
                           redo=redo, pilot=pilot)
    except RunLocked as e:
        print(f"DURDU: {e}. Önce onun bitmesini bekleyin (ilerleme: python tools/progress.py).")
        return 3


def _run_ai(cfg: Config, *, limit: int | None, yes: bool = False, estimate_only: bool = False,
            providers: dict | None = None, input_fn=input, redo: bool = False, pilot: bool = False) -> int:
    run_cfg = cfg.raw.get("run", {})
    if run_cfg.get("use_batch_api"):
        print("use_batch_api henüz desteklenmiyor (pilot için gerekmez). config.yaml'da false yapın.")
        return 2
    conn = db.connect(cfg.path("pipeline_db"))
    lock = threading.Lock()
    llm = LLMGateway(cfg, conn, lock, providers=providers)
    ctx = StageContext.create(cfg, conn, llm, lock)

    if not conn.execute("SELECT 1 FROM words LIMIT 1").fetchone():
        print("Önce `python -m wabeely ingest` çalıştırın.")
        return 2
    missing = [llm.spec(r).api_key_env for r in ("deepseek", "openai", "arbiter")
               if not llm.providers[r].has_key()]
    if missing and not estimate_only:
        print(f"Eksik API anahtarı: {', '.join(sorted(set(missing)))} (.env dosyasına ekleyin).")
        return 2

    limit = limit if limit is not None else run_cfg.get("limit")
    ids = select_words(cfg, conn, limit, pilot=pilot)
    if redo and not estimate_only:
        if not yes:
            ans = input_fn(f"--redo: {len(ids)} kelimenin aşama 2–3 sonuçları silinip yeniden üretilecek. Emin misiniz? [e/H] ")
            if ans.strip().lower() not in ("e", "evet", "y", "yes"):
                print("İptal edildi.")
                return 1
        reset_words(conn, ids)
    todo2 = [i for i in ids if (conn.execute(
        "SELECT status FROM stage_status WHERE entity='word' AND entity_id=? AND stage='senses'", (i,)
    ).fetchone() or ["pending"])[0] not in TERMINAL_SENSES]
    print(f"Seçim: {len(ids)} kelime ({len(todo2)} tanesi aşama 2'yi bekliyor).")
    print(format_estimate(cfg, llm, len(todo2) or len(ids)))
    todo2_set = set(todo2)
    miss = words_missing_natives(conn, [i for i in ids if i not in todo2_set], cfg.native_langs)
    if miss:
        n_tr = sum(len(content_stage.missing_natives(ctx, sid)) for wid in miss
                   for (sid,) in conn.execute("SELECT sense_id FROM senses WHERE word_id=?", (wid,)))
        spw = float(cfg.raw.get("estimate", {}).get("senses_per_word", 2.0))
        per = sum(l.usd for l in estimate(cfg, llm, 1) if l.prompt.startswith("translate")) / max(spw * len(cfg.native_langs), 1)
        print(f"Aşama 3b: {len(miss)} kelimede ~{n_tr} eksik çeviri (anlam × ana dil) → ~${n_tr * per:.2f}")
    if estimate_only:
        return 0
    if run_cfg.get("deepseek_offpeak_only"):
        spec = llm.spec("deepseek")
        if spec.pricing.is_peak(datetime.now(timezone.utc)):
            print("DeepSeek şu an yoğun saat tarifesinde ve run.deepseek_offpeak_only=true. İndirimli saatlerde tekrar çalıştırın.")
            return 2
    if not yes:
        ans = input_fn("Ücretli API çağrıları başlasın mı? [e/H] ").strip().lower()
        if ans not in ("e", "evet", "y", "yes"):
            print("İptal edildi.")
            return 1

    with conn:
        conn.execute("INSERT INTO runs(started_at, limit_n, redo, words) VALUES (?,?,?,?)",
                     (datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), limit, int(redo), len(todo2)))
    workers = int(run_cfg.get("concurrency", 6))
    stop = threading.Event()
    failures: list[str] = []

    def fail(entity, stage):
        def on_error(item, err):
            eid = item["word_id"]
            failures.append(f"{stage} word {eid} ({item['lemma']}): {err.splitlines()[0]}")
            if not err.startswith("stopped"):
                ctx.set_status(entity, eid, stage, "failed", err[:2000])
        return on_error

    word_rows = {r["word_id"]: r for r in conn.execute(
        f"SELECT * FROM words WHERE word_id IN ({','.join('?' * len(ids))})", ids)} if ids else {}
    print(f"\nAşama 2 (senses): {len(todo2)} kelime, {workers} paralel")
    _parallel([word_rows[i] for i in todo2], lambda w: senses_stage.process_word(ctx, w),
              workers, stop, "senses", fail("word", "senses"))

    with_senses = [i for i in ids if conn.execute(
        "SELECT 1 FROM senses s JOIN stage_status st ON st.entity='sense' AND st.entity_id=s.sense_id "
        "AND st.stage='content' WHERE s.word_id=? AND st.status NOT IN ('done','review') LIMIT 1", (i,)).fetchone()]
    if not stop.is_set():
        print(f"\nAşama 3 (content): {len(with_senses)} kelimenin anlamları")
        _parallel([word_rows[i] for i in with_senses], lambda w: content_stage.process_word_senses(ctx, w),
                  workers, stop, "content", fail("word", "content"))
    # decision 65: finished senses that lack a native language of this run (English + de/es/fr)
    need = words_missing_natives(conn, ids, cfg.native_langs)
    if need and not stop.is_set():
        print(f"\nAşama 3b (eksik ana dil çevirileri: {', '.join(cfg.native_langs)}): {len(need)} kelime")
        _parallel([word_rows[i] for i in need], lambda w: content_stage.add_missing_translations(ctx, w),
                  workers, stop, "translations", fail("word", "content"))

    t = llm.totals
    print(f"\nBitti. Çağrı: {t.calls} (önbellekten: {t.cache_hits}, hata: {t.errors}), bu çalıştırmanın maliyeti: ${t.cost_usd:.4f}")
    for role, usd in sorted(t.by_role.items()):
        print(f"  {role}: ${usd:.4f}")
    if failures:
        print(f"{len(failures)} kayıt başarısız (tekrar `run` ile yeniden denenir):")
        for f in failures[:10]:
            print("  " + f)
    if stop.is_set():
        print("Bütçe sınırına ulaşıldı; çalıştırma durduruldu.")
    print("Sonraki adım: python -m wabeely report   (sonra: python -m wabeely export)")
    return 0
