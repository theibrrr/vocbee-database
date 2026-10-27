"""Uygulama geliştirmesi için çok dilli test veritabanı (karar 57, plan D0). API yok. YAYINA GİRMEZ.

    python tools/make_dev_fixture.py                       # dist/content.db + data/dev_fixture/a1_dev.yaml
                                                           # → dist/content_dev.db
    python tools/publish_to_app.py --dev                   # → ../vocbee-app/assets/db/content_dev.db

İçerik:
  * content.db'nin tamamı (TR→EN A1–B2, gerçek veri).
  * 38 A1 kavramı için TR/DE/ES/FR hedef kelimeleri: hedef dilde tanım + örnek + ipuçları, 4 dile çeviri,
    DE/ES/FR isimlerinde cinsiyet (senses.grammar). Kavramlar İngilizce anlamlarla aynı concept_id'yi paylaşır.
  * Aynı 38 İngilizce A1 anlamına DE/ES/FR çevirileri (DE→EN, ES→EN, FR→EN çiftleri için).
  * Bulmacalar: EN için A1 havuzundan otomatik 8 bulmaca, diğer diller için yaml'daki elle seçilmiş çarklar.
  * meta: content_version = dev-a1-<tarih>, dev = true, pairs = [{target, native, levels}].
"""
from __future__ import annotations

import argparse
import json
import random
import re
import shutil
import sqlite3
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from wabeely.lang import load_language  # noqa: E402

LANGS = ["en", "tr", "de", "es", "fr"]
ID_BASE = 9_000_000          # dev ID'leri kalıcı ID kaydıyla çakışmasın
MIN_LEN, MAX_LEN = 3, 7


# ---------------------------------------------------------------- small crossword engine
ACROSS, DOWN = "across", "down"
STEP = {ACROSS: (0, 1), DOWN: (1, 0)}


class Grid:
    def __init__(self):
        self.cells, self.dirs, self.words = {}, {}, []

    def bbox(self):
        rs = [r for r, _ in self.cells]
        cs = [c for _, c in self.cells]
        return min(rs), max(rs), min(cs), max(cs)

    def fits(self, w, r, c, d):
        dr, dc = STEP[d]
        if (r - dr, c - dc) in self.cells or (r + len(w) * dr, c + len(w) * dc) in self.cells:
            return -1
        x = 0
        for i, ch in enumerate(w):
            cell = (r + i * dr, c + i * dc)
            cur = self.cells.get(cell)
            if cur is not None:
                if cur != ch or d in self.dirs[cell]:
                    return -1
                x += 1
            elif (cell[0] + dc, cell[1] + dr) in self.cells or (cell[0] - dc, cell[1] - dr) in self.cells:
                return -1
        return x if (x or not self.words) else -1

    def place(self, w, r, c, d):
        dr, dc = STEP[d]
        for i, ch in enumerate(w):
            cell = (r + i * dr, c + i * dc)
            self.cells[cell] = ch
            self.dirs.setdefault(cell, set()).add(d)
        self.words.append((w, r, c, d))

    def best(self, w, rng):
        best, key = None, None
        for (r, c), ch in list(self.cells.items()):
            for i, wch in enumerate(w):
                if wch != ch:
                    continue
                for d in (ACROSS, DOWN):
                    if d in self.dirs[(r, c)]:
                        continue
                    dr, dc = STEP[d]
                    pr, pc = r - i * dr, c - i * dc
                    x = self.fits(w, pr, pc, d)
                    if x < 0:
                        continue
                    self.place(w, pr, pc, d)
                    r0, r1, c0, c1 = self.bbox()
                    self.words.pop()
                    for j in range(len(w)):  # undo
                        cell = (pr + j * dr, pc + j * dc)
                        self.dirs[cell].discard(d)
                        if not self.dirs[cell]:
                            del self.dirs[cell], self.cells[cell]
                    h, wd = r1 - r0 + 1, c1 - c0 + 1
                    if max(h, wd) > 10:
                        continue
                    k = (x, -h * wd, -abs(h - wd), rng.random())
                    if key is None or k > key:
                        best, key = (pr, pc, d), k
        return best


def layout(words: list[str], seed: str) -> tuple[list, int, int] | None:
    """words: play forms (upper). Returns [(word, row, col, dir)], rows, cols — or None if < 2 words fit."""
    rng = random.Random(seed)
    order = sorted(words, key=lambda w: (-len(w), w))
    g = Grid()
    g.place(order[0], 0, 0, ACROSS)
    for w in order[1:]:
        pos = g.best(w, rng)
        if pos:
            g.place(w, *pos)
    if len(g.words) < 2:
        return None
    r0, r1, c0, c1 = g.bbox()
    return [(w, r - r0, c - c0, d) for w, r, c, d in g.words], r1 - r0 + 1, c1 - c0 + 1


# ---------------------------------------------------------------- helpers
def play_form(word: str, prof, cfg_lang: dict, pos: str = "") -> str | None:
    if " " in word.strip() or "-" in word:
        return None
    lw = prof.lower(word)
    if pos == "verb":  # karar 58: TR fiil kökü (gelmek → gel)
        for suf in (cfg_lang.get("play") or {}).get("verb_strip_suffixes") or []:
            if lw.endswith(suf) and len(lw) > len(suf):
                lw = lw[: -len(suf)]
                break
    pmap = {**((cfg_lang.get("play") or {}).get("map") or {}), **((cfg_lang.get("play") or {}).get("map_extra") or {})}
    lw = "".join(pmap.get(ch, ch) for ch in lw)
    if not (MIN_LEN <= len(lw) <= MAX_LEN) or not all(ch in prof.alphabet for ch in lw):
        return None
    return prof.upper(lw)


def cloze(example: str) -> tuple[str, str]:
    m = re.search(r"\{([^}]+)\}", example)
    if not m:
        raise ValueError(f"no {{form}} in example: {example}")
    return example.replace(m.group(0), m.group(1)), example.replace(m.group(0), "____")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default=str(ROOT / "dist" / "content.db"))
    ap.add_argument("--fixture", default=str(ROOT / "data" / "dev_fixture" / "a1_dev.yaml"))
    ap.add_argument("--out", default=str(ROOT / "dist" / "content_dev.db"))
    ap.add_argument("--en-puzzles", type=int, default=8)
    a = ap.parse_args()

    fx = yaml.safe_load(open(a.fixture, encoding="utf-8"))
    langdir = ROOT / "languages"
    prof = {l: load_language(l, langdir) for l in LANGS}
    raw = {l: yaml.safe_load(open(langdir / f"{l}.yaml", encoding="utf-8")) for l in LANGS}

    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(a.base, out)
    c = sqlite3.connect(out)
    c.execute("PRAGMA foreign_keys = OFF")

    # languages: all five are target and native in the dev db
    for l in LANGS:
        c.execute("INSERT OR REPLACE INTO languages(code, name, name_en, alphabet, is_target, is_native) VALUES (?,?,?,?,1,1)",
                  (l, prof[l].name, prof[l].name_en, prof[l].alphabet))

    nid = {"word": ID_BASE, "sense": ID_BASE, "example": ID_BASE, "puzzle": ID_BASE}

    def new(kind):
        nid[kind] += 1
        return nid[kind]

    stats = Counter()
    by_lang_sense: dict[str, dict[str, int]] = {l: {} for l in LANGS}   # lang -> {lemma: sense_id}
    for con in fx["concepts"]:
        en_lemma, en_key = con["en"].split(":")
        row = c.execute("SELECT s.sense_id, s.concept_id, s.pos FROM senses s JOIN words w USING(word_id) "
                        "WHERE w.lang='en' AND w.lemma=? AND s.sense_key=?", (en_lemma, en_key)).fetchone()
        if not row:
            raise SystemExit(f"EN sense not found: {con['en']}")
        en_sid, concept_id, en_pos = row
        by_lang_sense["en"][en_lemma] = en_sid
        words = {"en": en_lemma, **{l: con[l]["w"] for l in LANGS if l != "en"}}
        # EN sense: add de/es/fr translations (tr already exists)
        for n in ("de", "es", "fr"):
            c.execute("INSERT OR REPLACE INTO translations(sense_id, native_lang, rank, text) VALUES (?,?,1,?)", (en_sid, n, words[n]))
            c.execute("INSERT OR REPLACE INTO hints(sense_id, hint_type, lang, text, gives_away) VALUES (?, 'translation', ?, ?, 0)",
                      (en_sid, n, words[n]))
            stats["en_translations"] += 1
        # target senses in tr / de / es / fr
        for l in ("tr", "de", "es", "fr"):
            e = con[l]
            lemma = e["w"]
            pf = play_form(lemma, prof[l], raw[l], e.get("pos") or en_pos)
            wid = c.execute("SELECT word_id FROM words WHERE lang=? AND lemma=?", (l, lemma)).fetchone()
            wid = wid[0] if wid else None
            if wid is None:
                wid = new("word")
                c.execute("INSERT INTO words(word_id, lang, lemma, play_form, freq_rank) VALUES (?,?,?,?,NULL)", (wid, l, lemma, pf))
            sid = new("sense")
            grammar = json.dumps({"gender": e["g"]}) if e.get("g") else None
            c.execute("INSERT INTO senses(sense_id, word_id, concept_id, sense_key, pos, cefr, game_eligible, commonness, grammar, status) "
                      "VALUES (?,?,?,?,?,'A1',?,1.0,?,'active')",
                      (sid, wid, concept_id, en_key, e.get("pos") or en_pos, 1 if pf else 0, grammar))
            full, clz = cloze(e["ex"])
            c.execute("INSERT INTO definitions(sense_id, lang, text) VALUES (?,?,?)", (sid, l, e["def"]))
            c.execute("INSERT INTO examples(example_id, sense_id, lang, rank, text) VALUES (?,?,?,1,?)", (new("example"), sid, l, full))
            c.execute("INSERT INTO hints(sense_id, hint_type, lang, text, gives_away) VALUES (?, 'definition', ?, ?, 0)", (sid, l, e["def"]))
            c.execute("INSERT INTO hints(sense_id, hint_type, lang, text, gives_away) VALUES (?, 'cloze', ?, ?, 0)", (sid, l, clz))
            for n in LANGS:
                if n == l:
                    continue
                c.execute("INSERT INTO translations(sense_id, native_lang, rank, text) VALUES (?,?,1,?)", (sid, n, words[n]))
                c.execute("INSERT INTO hints(sense_id, hint_type, lang, text, gives_away) VALUES (?, 'translation', ?, ?, 0)",
                          (sid, n, words[n]))
            by_lang_sense[l][lemma] = sid
            stats[f"{l}_senses"] += 1

    # ---------------- puzzles
    def add_puzzle(lang, wheel, items, seed):
        """items: [(play_form, sense_id)]"""
        lay = layout([p for p, _ in items], seed)
        if not lay:
            return False
        placed, rows, cols = lay
        sid_of = dict(items)
        pid = new("puzzle")
        q = round(len(placed) / max(len(items), 1), 3)
        c.execute("INSERT INTO puzzles(puzzle_id, lang, cefr, wheel, rows, cols, quality) VALUES (?,?,?,?,?,?,?)",
                  (pid, lang, "A1", wheel, rows, cols, q))
        for w, r, col, d in placed:
            c.execute("INSERT INTO puzzle_words(puzzle_id, sense_id, answer, row, col, direction, level_role) VALUES (?,?,?,?,?,?,'target')",
                      (pid, sid_of[w], w, r, col, d))
        stats[f"{lang}_puzzles"] += 1
        return True

    for l, specs in (fx.get("puzzles") or {}).items():
        for i, p in enumerate(specs):
            items = []
            for lemma in p["words"]:
                sid = by_lang_sense[l].get(lemma)
                pf = c.execute("SELECT w.play_form FROM senses s JOIN words w USING(word_id) WHERE s.sense_id=?", (sid,)).fetchone()
                if sid is None or not pf or not pf[0]:
                    raise SystemExit(f"puzzle word not usable: {l} {lemma}")
                assert not (Counter(pf[0]) - Counter(p["wheel"])), f"{pf[0]} not spellable from {p['wheel']}"
                items.append((pf[0], sid))
            add_puzzle(l, p["wheel"], items, f"dev:{l}:{i}")

    # EN: wheels from the A1 pool (most common game sense per word), deterministic
    pool = {}
    for pf, sid in c.execute("SELECT w.play_form, s.sense_id FROM senses s JOIN words w USING(word_id) "
                             "WHERE w.lang='en' AND s.cefr='A1' AND s.game_eligible=1 AND w.play_form IS NOT NULL "
                             "ORDER BY w.lemma, s.commonness"):
        pool.setdefault(pf, sid)
    made, used = 0, set()
    for wheel in sorted((w for w in pool if len(w) in (5, 6)), key=lambda w: (len(w), w)):
        if made >= a.en_puzzles:
            break
        sub = [w for w in pool if w not in used and not (Counter(w) - Counter(wheel))]
        if len(sub) < 4 or wheel in used:
            continue
        sub = sorted(sub, key=lambda w: (-len(w), w))[:6]
        if add_puzzle("en", wheel, [(w, pool[w]) for w in sub], f"dev:en:{wheel}"):
            made += 1
            used.update(sub)

    # ---------------- meta + attributions
    pairs = []
    for t in LANGS:
        for n in LANGS:
            if t == n:
                continue
            lv = [r[0] for r in c.execute(
                "SELECT DISTINCT s.cefr FROM senses s JOIN words w USING(word_id) WHERE w.lang=? AND s.status='active' AND "
                "EXISTS (SELECT 1 FROM translations x WHERE x.sense_id=s.sense_id AND x.native_lang=?) ORDER BY s.cefr", (t, n))]
            if lv:
                pairs.append({"target": t, "native": n, "levels": lv})
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    for k, v in {"content_version": f"dev-a1-{now[:10]}", "dev": "true", "built_at": now,
                 "pairs": json.dumps(pairs), "native_langs": json.dumps(LANGS), "target_lang": json.dumps(LANGS)}.items():
        c.execute("INSERT OR REPLACE INTO meta(key, value) VALUES (?,?)", (k, v))
    c.execute("INSERT OR REPLACE INTO attributions(source, name, url, license, citation) VALUES "
              "('wabeely_dev', 'Wabeely dev fixture', '', 'internal, not for release', "
              "'Hand-written A1 test data for app development (TR/DE/ES/FR targets). Not part of any release.')")
    c.commit()
    ok = c.execute("PRAGMA integrity_check").fetchone()[0]
    c.execute("VACUUM")
    c.close()
    print(f"{out}: integrity {ok}")
    print(dict(stats))
    print(f"çiftler: {len(pairs)}; " + ", ".join(f"{p['native']}→{p['target']} {'/'.join(p['levels'])}" for p in pairs[:6]) + " …")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
