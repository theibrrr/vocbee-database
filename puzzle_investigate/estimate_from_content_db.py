"""Bulmaca + eşleştirme TAHMİNİ, son content.db üzerinde (API yok, deterministik).

Kurallar (docs/decisions.md 7, 9, 10, 13, 14):
  * komşu seviyeden en fazla %15 x N ödünç (N = seviyenin hedef kelime sayısı)
  * bulmaca başına en fazla 1 üst seviye kelime, en az 2 hedef kelime
  * bir kelime aynı seviyenin en fazla 3 bulmacasında
  * eşleştirme: her anlam kendi seviyesinde >= 3 kez görülür (grid + eşleştirme), tur başına 6 çift

Havuz: oyuna uygun anlamı olan, 3–7 harfli kelimeler; kelimenin seviyesi = oyuna uygun anlamlarının en düşük CEFR'i;
sadece işlev kelimesi olanlar hariç. Grid motoru generate_puzzles(_v2).py'den.

    python puzzle_investigate/estimate_from_content_db.py [dist/content.db] [--share 0.15] [--views 3] [--pairs 6]

Çıktı: puzzle_investigate/out_estimate/ (git'e girmez). Son sonuç: docs/findings/puzzle_estimate_2026-10-14.md
"""
import argparse, json, math, sqlite3, sys
from collections import defaultdict, Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(HERE))
import generate_puzzles as v1          # noqa: E402
import generate_puzzles_v2 as v2       # noqa: E402
import yaml                            # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("db", nargs="?", default=str(ROOT / "dist" / "content.db"))
ap.add_argument("--share", type=float, default=0.15)
ap.add_argument("--views", type=int, default=3)
ap.add_argument("--pairs", type=int, default=6)
a = ap.parse_args()
LV = v1.POOL_LEVELS


def load_pool(db_path, scenario, lang, min_len, max_len):
    c = sqlite3.connect(a.db)
    by = defaultdict(list)
    for wid, lemma, pos, cefr in c.execute(
            "SELECT w.word_id, w.lemma, s.pos, s.cefr FROM senses s JOIN words w USING(word_id) "
            "WHERE s.game_eligible=1 AND w.play_form IS NOT NULL AND s.status='active'"):
        lemma = lang.lower(lemma)
        if lang.is_game_word(lemma, min_len, max_len):
            by[lemma].append((LV.index(cefr), wid, pos, cefr))
    pool = {}
    for lemma, es in by.items():
        if all(e[2] in v1.FUNCTION_POS for e in es):
            continue
        es.sort()
        _, wid, _, cefr = es[0]
        pool[lemma] = v1.Lemma(lemma, wid, cefr, sorted({e[2] for e in es}))
    return pool


CUR = {}
_roles = v2.roles_for


def roles_for(level):
    CUR["level"] = level
    return _roles(level)


class Budget(v2.Budget):
    def __init__(self, mode, level_of, sizes, n_targets=0):
        super().__init__("pool", level_of, sizes, n_targets)
        self.limit = {lv: int(n_targets * a.share) for lv in sizes}

    def allow(self, word, t_now, pending_nb):
        t = LV.index(CUR["level"])
        if LV.index(self.level_of[word]) > t and any(LV.index(self.level_of[w]) > t for w in pending_nb):
            return False   # karar 13: bulmaca başına en fazla 1 üst seviye kelime
        return super().allow(word, t_now, pending_nb)


v2.load_pool, v2.roles_for, v2.Budget = load_pool, roles_for, Budget
cfg = yaml.safe_load((ROOT / "config.yaml").read_text(encoding="utf-8"))
out = HERE / "out_estimate"; out.mkdir(exist_ok=True)
tag = f"s{int(a.share * 100)}"
st = v2.run(tag, "content", v1.MIN_WORDS_STRICT, 2, cfg, out, 3, "level", "pool")

c = sqlite3.connect(a.db)
pz = sqlite3.connect(out / f"puzzles_{tag}.db")
grid = Counter()
for lv, ans, role in pz.execute("SELECT z.cefr, w.answer, w.level_role FROM puzzle_words w JOIN puzzles z USING(puzzle_id)"):
    if role == "target":
        grid[(lv, ans.lower())] += 1
summary = {}
print(f"\n{'':4}{'kelime':>8}{'anlam':>8}{'bulmaca':>9}{'gridde':>8}{'sadece eşl.':>12}{'eşleştirme':>12}")
for lv in v1.PUZZLE_LEVELS:
    rows = c.execute("SELECT w.lemma, s.game_eligible, w.play_form IS NOT NULL FROM senses s JOIN words w USING(word_id) "
                     "WHERE s.cefr=? ORDER BY w.lemma, s.commonness", (lv,)).fetchall()
    credited, need, ingrid = set(), 0, 0
    for lemma, g, fits in rows:
        u = 0
        if g and fits and lemma not in credited and grid[(lv, lemma)]:
            u = min(grid[(lv, lemma)], a.views); credited.add(lemma); ingrid += 1
        need += max(0, a.views - u)
    words = c.execute("SELECT count(distinct word_id) FROM senses WHERE cefr=?", (lv,)).fetchone()[0]
    n_puz = st["levels"][lv]["puzzles"]
    summary[lv] = dict(words=words, senses=len(rows), puzzles=n_puz, senses_in_grid=ingrid,
                       matching_only=len(rows) - ingrid, matching_rounds=math.ceil(need / a.pairs))
    s = summary[lv]
    print(f"{lv:4}{words:>8}{len(rows):>8}{n_puz:>9}{ingrid:>8}{s['matching_only']:>12}{s['matching_rounds']:>12}")
(out / f"summary_{tag}.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
