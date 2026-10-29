"""`python -m wabeely report`: agreement rates, arbiter/review share, cost,
10k projection and a random 50-sense CSV for manual checking."""

from __future__ import annotations

import csv
import random
from datetime import datetime, timezone
from pathlib import Path

from wabeely import csvio, db
from wabeely.config import Config

STAGE_LABELS = {
    "senses_unsuitable": "2a uygunluk (özel isim vb.)",
    "senses_propose": "2a sense listesi birebir eşleşti",
    "senses_keep": "2c keep *",
    "senses_cefr": "2c CEFR tam eşit",
    "senses_cefr_near": "2c CEFR ±1 seviye *",
    "senses_game": "2c game_eligible *",
    "content_audit_first_pass": "3 tanım/örnek ilk denetimde geçti *",
}
# Acceptance gate (user decision 2026-09-26): CEFR within one level and translation
# mutual acceptance count as agreement. Exact-match rates are still shown.
CORE_STAGES = ("senses_keep", "senses_cefr_near", "senses_game", "content_audit_first_pass")


def _label(stage: str) -> str:
    if stage in STAGE_LABELS:
        return STAGE_LABELS[stage]
    if stage.startswith("translation_accept_"):
        return f"3 çeviri karşılıklı kabul ({stage.rsplit('_', 1)[1]}) *"
    if stage.startswith("translation_"):
        return f"3 çeviri birebir aynı ({stage.rsplit('_', 1)[1]})"
    return stage


def _in_gate(stage: str) -> bool:
    return stage in CORE_STAGES or stage.startswith("translation_accept_")


def build_report(cfg: Config, conn, sample_size: int = 50) -> tuple[str, Path | None]:
    lines = [f"Wabeely rapor — {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC", ""]

    # agreement --------------------------------------------------------
    rows = conn.execute("SELECT stage, COUNT(*) n, SUM(agreed) a FROM comparisons GROUP BY stage ORDER BY stage").fetchall()
    lines.append("Model uyuşması (DeepSeek ↔ OpenAI):")
    core_n = core_a = 0
    for r in rows:
        label = _label(r["stage"])
        pct = 100.0 * r["a"] / r["n"] if r["n"] else 0
        lines.append(f"  {label:42} {r['a']:5}/{r['n']:<5} %{pct:5.1f}")
        if _in_gate(r["stage"]):
            core_n += r["n"]
            core_a += r["a"]
    overall = 100.0 * core_a / core_n if core_n else 0.0
    threshold = 100.0 * float(cfg.raw.get("acceptance", {}).get("min_agreement", 0.85))
    present = {r["stage"] for r in rows}
    missing = [st for st in CORE_STAGES if st not in present]
    if not any(st.startswith("translation_accept_") for st in present):
        missing.append("translation_accept_*")
    if missing:
        verdict = f"EKSİK ÖLÇÜT {missing} — eski prompt'larla üretilmiş; `run --limit N --redo` ile yeniden çalıştırın"
    else:
        verdict = "GEÇTİ" if overall >= threshold else "ALTINDA — önce prompt'ları düzeltin"
    lines.append(f"  {'GENEL (* işaretliler)':42} {core_a:5}/{core_n:<5} %{overall:5.1f}  → eşik %{threshold:.0f}: {verdict}")
    lines.append("")

    # decisions --------------------------------------------------------
    def share(table: str, where: str = "") -> str:
        q = f"SELECT decided_by, COUNT(*) FROM {table} {where} GROUP BY decided_by"
        parts = conn.execute(q).fetchall()
        tot = sum(p[1] for p in parts)
        return ", ".join(f"{p[0]}: {p[1]} (%{100 * p[1] / tot:.0f})" for p in parts) if tot else "-"

    lines.append("Karar kaynakları:")
    lines.append(f"  sense adayları: {share('sense_candidates')}")
    lines.append(f"  çeviriler (birincil): {share('translations', 'WHERE is_primary=1')}")
    lines.append(f"  tanımlar: {share('definitions')}")
    st = conn.execute("SELECT stage, status, COUNT(*) FROM stage_status GROUP BY stage, status ORDER BY stage, status").fetchall()
    lines.append("  aşama durumları: " + ", ".join(f"{s[0]}/{s[1]}={s[2]}" for s in st))
    n_senses = conn.execute("SELECT COUNT(*) FROM senses").fetchone()[0]
    disputed = conn.execute("SELECT COUNT(*) FROM senses WHERE cefr_disputed=1").fetchone()[0]
    n_words = conn.execute("SELECT COUNT(DISTINCT word_id) FROM senses").fetchone()[0]
    lines.append(f"  onaylı anlam: {n_senses} / {n_words} kelime (cefr_disputed: {disputed})")
    pos_rows = conn.execute("SELECT pos, COUNT(*) FROM senses GROUP BY pos ORDER BY 2 DESC").fetchall()
    lines.append("  türe göre: " + ", ".join(f"{p[0]} {p[1]}" for p in pos_rows))
    dup = conn.execute(
        """SELECT COUNT(*) FROM (SELECT s.word_id, t.text FROM senses s JOIN translations t ON t.sense_id=s.sense_id
             AND t.is_primary=1 GROUP BY s.word_id, t.lang, t.text HAVING COUNT(*) > 1)""").fetchone()[0]
    lines.append(f"  aynı kelimede aynı birincil karşılığa sahip anlam grubu: {dup} (pilot 2: 22, pilot 3: 18)")
    per_word = [r[0] for r in conn.execute("SELECT COUNT(*) FROM senses GROUP BY word_id")]
    if per_word:
        dist = {k: per_word.count(k) for k in sorted(set(per_word))}
        lines.append(f"  kelime başına anlam: ort. {sum(per_word) / len(per_word):.2f}, dağılım {dist} "
                     "(pilot 3: ort. 2.28, {1: 25, 2: 29, 3: 17, 4: 16})")
    merged = conn.execute(
        "SELECT w.lemma, c.sense_key, c.merged_into FROM sense_candidates c JOIN words w USING(word_id) "
        "WHERE c.status='merged' ORDER BY w.lemma").fetchall()
    sample = ", ".join(f"{m[0]}:{m[1]}→{m[2]}" for m in merged[:8])
    lines.append(f"  çeviri parmak iziyle birleştirilen aday: {len(merged)}" + (f" ({sample}{' …' if len(merged) > 8 else ''})" if merged else ""))
    rq = conn.execute("SELECT kind, COUNT(*) FROM review_queue WHERE status='open' GROUP BY kind").fetchall()
    lines.append("  inceleme kuyruğu (açık): " + (", ".join(f"{k}: {n}" for k, n in rq) or "0"))
    lines.append("")

    # cost -------------------------------------------------------------
    cost = conn.execute("SELECT COALESCE(SUM(cost_usd),0), COUNT(*), SUM(status='error') FROM llm_calls").fetchone()
    by_role = conn.execute("SELECT role, model, COUNT(*), COALESCE(SUM(cost_usd),0), COALESCE(SUM(input_tokens),0), "
                           "COALESCE(SUM(output_tokens),0) FROM llm_calls GROUP BY role, model").fetchall()
    processed = conn.execute("SELECT COUNT(*) FROM stage_status WHERE entity='word' AND stage='senses' "
                             "AND status IN ('done','review','unsuitable','no_senses')").fetchone()[0]
    lines.append(f"Maliyet (tüm çalıştırmalar toplamı): ${cost[0]:.4f} ({cost[1]} çağrı, {cost[2] or 0} hatalı)")
    for r in by_role:
        lines.append(f"  {r[0]:8} {r[1]:18} {r[2]:6} çağrı  in {r[4]:>9} tok  out {r[5]:>9} tok  ${r[3]:.4f}")
    last = conn.execute("SELECT * FROM runs ORDER BY run_id DESC LIMIT 1").fetchone()
    if last is not None and last["words"]:
        lc = conn.execute("SELECT COALESCE(SUM(cost_usd),0), COUNT(*) FROM llm_calls WHERE created_at >= ?",
                          (last["started_at"],)).fetchone()
        per = lc[0] / last["words"]
        lines.append(f"  son çalıştırma ({last['started_at']}, {last['words']} kelime): ${lc[0]:.4f}, {lc[1]} çağrı "
                     f"→ kelime başına ${per:.5f} → 10.000 kelime için ~${per * 10000:.2f}")
    elif processed:
        per = cost[0] / processed
        lines.append(f"  işlenen kelime: {processed} → kelime başına ${per:.5f} → 10.000 kelime için ~${per * 10000:.2f}")
    lines.append("")

    # sample CSV -------------------------------------------------------
    out_path = None
    ids = [r[0] for r in conn.execute(
        "SELECT s.sense_id FROM senses s JOIN stage_status st ON st.entity='sense' AND st.entity_id=s.sense_id "
        "AND st.stage='content' AND st.status IN ('done','review') ORDER BY s.sense_id")]
    if ids:
        rng = random.Random(int(cfg.raw["puzzle"]["random_seed"]))
        pick = sorted(rng.sample(ids, min(sample_size, len(ids))))
        reports = cfg.root / "reports"
        reports.mkdir(exist_ok=True)
        out_path = reports / f"check_{len(pick)}_senses{target_suffix(cfg)}.csv"
        natives = cfg.native_langs
        with open(out_path, "w", encoding="utf-8-sig", newline="") as f:
            w = csvio.writer(f)
            w.writerow(["sense_id", "lemma", "pos", "sense_key", "gloss", "cefr", "cefr_disputed", "game_eligible",
                        "definition", "example"] + [f"{n}_primary" for n in natives]
                       + [f"{n}_alternatives" for n in natives] + ["ok (e/h)", "note"])
            for sid in pick:
                s = conn.execute("SELECT s.*, w.lemma, w.lang FROM senses s JOIN words w USING(word_id) "
                                 "WHERE s.sense_id=?", (sid,)).fetchone()
                d = conn.execute("SELECT text FROM definitions WHERE sense_id=? AND lang=?", (sid, s["lang"])).fetchone()
                e = conn.execute("SELECT text FROM examples WHERE sense_id=? AND lang=?", (sid, s["lang"])).fetchone()
                prim = [(conn.execute("SELECT text FROM translations WHERE sense_id=? AND lang=? AND is_primary=1",
                                      (sid, n)).fetchone() or [""])[0] for n in natives]
                alts = ["; ".join(r[0] for r in conn.execute(
                    "SELECT text FROM translations WHERE sense_id=? AND lang=? AND is_primary=0", (sid, n))) for n in natives]
                w.writerow([sid, s["lemma"], s["pos"], s["sense_key"], s["gloss"], s["cefr"], s["cefr_disputed"],
                            s["game_eligible"], d[0] if d else "", e[0] if e else ""] + prim + alts + ["", ""])
        lines.append(f"Elle kontrol için {len(pick)} rastgele sense: {out_path.relative_to(cfg.root)}")
    return "\n".join(lines), out_path


def target_suffix(cfg: Config) -> str:
    """reports/report.txt stays the English (legacy) report; other targets get report_<lang>.txt (decision 63)."""
    t = cfg.raw.get("active_target")
    return f"_{t}" if t and t != "en" else ""


def run_report(cfg: Config) -> int:
    conn = db.connect(cfg.path("pipeline_db"))
    text, _ = build_report(cfg, conn)
    print(text)
    reports = cfg.root / "reports"
    reports.mkdir(exist_ok=True)
    (reports / f"report{target_suffix(cfg)}.txt").write_text(text, encoding="utf-8")
    return 0
