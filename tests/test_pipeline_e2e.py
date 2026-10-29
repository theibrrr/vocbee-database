"""End-to-end stage 2–3 run + export with fake providers (no network, no cost).
v2 design: senses per written word (POS on the sense), concepts, hints, content.db."""

import csv
import json
import shutil
import tempfile
import unittest
from pathlib import Path

import yaml

from wabeely import db
from wabeely.config import PROJECT_ROOT, load_config
from wabeely.export import run_export
from wabeely.ingest import run_ingest
from wabeely.llm import FakeProvider, provider_spec
from wabeely.report import build_report
from wabeely.review import export_review, import_review
from wabeely.stages.run import run_ai

def fp(tr: str, de: str, es: str) -> list[dict]:
    return [{"lang": "tr", "word": tr}, {"lang": "de", "word": de}, {"lang": "es", "word": es}]


PROPOSALS = {
    ("bank", "deepseek"): [{"sense_key": "money_institution", "pos": "noun", "gloss": "an organization that keeps and lends money",
                            "fingerprint": fp("banka", "Bank", "banco")},
                           {"sense_key": "river_side", "pos": "noun", "gloss": "the land along the side of a river",
                            "fingerprint": fp("kıyı", "Ufer", "orilla")}],
    ("bank", "openai"): [{"sense_key": "financial_institution", "pos": "noun", "gloss": "an organization that keeps and lends money",
                          "fingerprint": fp("Banka", "die Bank", "el banco")},
                         {"sense_key": "river_bank", "pos": "noun", "gloss": "land beside a river",
                          "fingerprint": fp("nehir kıyısı", "Ufer", "ribera")}],
    # same meaning proposed in different parts of speech -> one sense; a POS not in the list is dropped
    ("right", "deepseek"): [{"sense_key": "direction_side", "pos": "adverb", "gloss": "toward the side opposite to left",
                             "fingerprint": fp("sağ", "rechts", "derecha")},
                            {"sense_key": "legal_claim", "pos": "verb", "gloss": "a moral or legal entitlement",
                             "fingerprint": fp("hak", "Recht", "derecho")}],
    ("right", "openai"): [{"sense_key": "direction_side", "pos": "adjective", "gloss": "on the side opposite to left",
                           "fingerprint": fp("sağ", "rechts", "derecha")}],
    # two senses with the same translation in tr/de/es -> merged by the code before voting
    ("needle", "deepseek"): [{"sense_key": "sewing_tool", "pos": "noun", "gloss": "thin pointed tool for sewing",
                              "fingerprint": fp("iğne", "Nadel", "aguja")},
                             {"sense_key": "medical_injection", "pos": "noun", "gloss": "hollow tube for giving injections",
                              "fingerprint": fp("iğne", "die Nadel", "la aguja")}],
    ("needle", "openai"): [{"sense_key": "sewing", "pos": "noun", "gloss": "thin pointed tool for sewing",
                            "fingerprint": fp("İğne", "Nadel", "aguja")}],
    # pilot 4 bug: duplicates were merged BEFORE the vote, the kept one was then dropped and the word
    # lost every sense. Now the dedupe runs after the vote among approved candidates only.
    ("derby", "deepseek"): [{"sense_key": "horse_race", "pos": "noun", "gloss": "a famous yearly horse race",
                             "fingerprint": fp("derbi", "Derby", "derbi")},
                            {"sense_key": "local_match", "pos": "noun", "gloss": "a match between two local teams",
                             "fingerprint": fp("derbi", "Derby", "derbi")}],
    ("derby", "openai"): [{"sense_key": "horse_race", "pos": "noun", "gloss": "a famous yearly horse race",
                           "fingerprint": fp("derbi", "Derby", "derbi")},
                          {"sense_key": "local_match", "pos": "noun", "gloss": "a match between two local teams",
                           "fingerprint": fp("derbi", "Derby", "derbi")}],
}


def first_pos(v: dict) -> str:
    return v["pos_list"].split(" (")[0]


def responder(prompt: str, v: dict, role: str) -> dict:
    lemma = v.get("lemma")
    if prompt == "senses_propose":
        assert "max_senses" in v and "pos_list" in v
        if lemma == "collins":
            return {"unsuitable": True, "unsuitable_reason": "surname", "senses": []}
        return {"unsuitable": False, "unsuitable_reason": "",
                "senses": PROPOSALS.get((lemma, role), [{"sense_key": "main", "pos": first_pos(v),
                                                         "gloss": "basic meaning number one",
                                                         "fingerprint": fp(f"{lemma}-tr", f"{lemma}-de", f"{lemma}-es")}])}
    if prompt == "senses_merge":
        return {"groups": [
            {"sense_key": "money_institution", "pos": "noun", "gloss": "an organization that keeps and lends money",
             "a_keys": ["money_institution"], "b_keys": ["financial_institution"]},
            {"sense_key": "river_side", "pos": "noun", "gloss": "the land along the side of a river",
             "a_keys": ["river_side"], "b_keys": ["river_bank"]}]}
    if prompt == "senses_vote":
        votes = []
        for i, c in enumerate(v["candidates"]):
            assert "pos" in c
            keep = not (lemma == "late" and role == "openai") and c["sense_key"] != "horse_race"
            cefr = "A1"
            if c["sense_key"] == "river_side":
                cefr = "B1" if role == "deepseek" else "B2"
            votes.append({"sense_key": c["sense_key"], "keep": keep, "cefr": cefr, "game_eligible": True,
                          "commonness_rank": i + 1, "reason": "r"})
        return {"votes": votes}
    if prompt == "senses_arbiter":
        return {"keep": True, "cefr": "A1", "game_eligible": True, "confident": False, "reason": "unclear"}
    if prompt in ("translate", "translate_check", "translate_arbiter"):
        # v6: translations are made after the example sentence and see it
        assert v.get("example") and lemma.lower()[:3] in v["example"].lower(), v.get("example")
        assert "other_senses" in v
    if prompt == "translate":
        table = {"money_institution": ("banka", "Banka"), "river_side": ("kıyı", "nehir kenarı"),
                 "main": ("TABAK", "tabak"), "direction_side": ("sağ", "sağ"), "sewing_tool": ("iğne", "iğne"),
                 "local_match": ("derbi", "derbi")}
        a, b = table.get(v["sense_key"], ("x", "x"))
        if lemma == "late":
            a, b = "geç", "GEÇ"
        return {"translation": a if role == "deepseek" else b, "alternatives": []}
    if prompt == "translate_check":
        better = "own" if v["own"] == "nehir kenarı" else "proposed" if v["proposed"] == "nehir kenarı" else "equal"
        return {"acceptable": True, "better": better, "reason": "ok"}
    if prompt == "content_generate":
        if lemma == "plate" and not v["feedback"]:
            return {"definition": "a plate for food", "example": "Plate.", "form_used": "plate"}
        if lemma == "bank" and v["sense_key"] == "money_institution" and not v["feedback"]:
            # word-family member "banking" in the definition -> deterministic retry (it is a hint)
            return {"definition": "a place for banking", "form_used": "bank",
                    "example": "I took my salary to the bank and saved it."}
        again = " again" if v["feedback"] else ""
        k = v["sense_key"].split("_")[0]
        templates = ["People often talk about the {w} near the {k}{a}.",
                     "My old teacher showed us a {w} from {k} land{a}.",
                     "Yesterday a small {w} appeared in our {k} garden{a}.",
                     "Everyone in the village needs a {w} for {k} work{a}."]
        t = templates[sum(map(ord, v["sense_key"])) % len(templates)]
        return {"definition": v["gloss"], "form_used": lemma, "example": t.format(w=lemma, k=k, a=again)}
    if prompt == "content_audit":
        ok = v["sense_key"] != "river_side" or "again" in v["example"]
        return {"passed": ok, "checks": {k: ok for k in ["definition_matches_sense", "definition_avoids_lemma",
                "example_matches_sense", "example_level_ok", "example_not_definition", "natural_and_grammatical",
                "no_sensitive_content"]},
                "feedback": "" if ok else "use simpler words"}
    raise AssertionError(prompt)


class PipelineE2E(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        shutil.copytree(PROJECT_ROOT / "languages", self.tmp / "languages")
        shutil.copytree(PROJECT_ROOT / "prompts", self.tmp / "prompts")
        raw = self.tmp / "data/raw/cefrj"
        raw.mkdir(parents=True)
        with open(raw / "mini.csv", "w", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            w.writerow(["headword", "pos", "CEFR", "CoreInventory 1", "CoreInventory 2", "Threshold"])
            for row in [("bank", "noun", "A1"), ("late", "adjective", "A1"), ("plate", "noun", "A2"),
                        ("collins", "noun", "B2"), ("right", "adjective", "A1"), ("right", "adverb", "A1"),
                        ("needle", "noun", "B1"), ("derby", "noun", "B2")]:
                w.writerow([*row, "", "", ""])
        cfg = yaml.safe_load((PROJECT_ROOT / "config.yaml").read_text(encoding="utf-8"))
        cfg["sources"]["en"] = [dict(cfg["sources"]["en"][0], path="data/raw/cefrj/mini.csv")]
        cfg["run"]["concurrency"] = 2
        cfg["export"].pop("targets", None)   # this test covers the single-target export (1.x); multi: test_export_multi
        (self.tmp / "config.yaml").write_text(yaml.safe_dump(cfg, allow_unicode=True), encoding="utf-8")
        self.cfg = load_config(self.tmp / "config.yaml", root=self.tmp)
        conn = db.connect(self.cfg.path("pipeline_db"))
        run_ingest(self.cfg, conn)
        conn.close()
        self.providers = {r: FakeProvider(provider_spec(self.cfg, r), responder) for r in ("deepseek", "openai", "arbiter")}

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def run_pipeline(self):
        rc = run_ai(self.cfg, limit=None, yes=True, providers=self.providers)
        self.assertEqual(rc, 0)
        return db.connect(self.cfg.path("pipeline_db"))

    def test_full_flow(self):
        conn = self.run_pipeline()
        status = {r["lemma"]: r["status"] for r in conn.execute(
            "SELECT w.lemma, st.status FROM stage_status st JOIN words w ON w.word_id=st.entity_id "
            "WHERE st.entity='word' AND st.stage='senses'")}
        self.assertEqual(status, {"bank": "done", "late": "review", "plate": "done", "collins": "unsuitable",
                                  "right": "done", "needle": "done", "derby": "done"})
        derby = {r["sense_key"]: r["status"] for r in conn.execute(
            "SELECT c.sense_key, c.status FROM sense_candidates c JOIN words w USING(word_id) WHERE w.lemma='derby'")}
        self.assertEqual(derby, {"horse_race": "dropped", "local_match": "approved"})

        # translation fingerprint: needle sewing + injection share iğne/Nadel/aguja -> one sense
        needle = [r["sense_key"] for r in conn.execute(
            "SELECT s.sense_key FROM senses s JOIN words w USING(word_id) WHERE w.lemma='needle'")]
        self.assertEqual(needle, ["sewing_tool"])
        merged = conn.execute("SELECT c.sense_key, c.merged_into, c.fingerprint FROM sense_candidates c "
                              "JOIN words w USING(word_id) WHERE w.lemma='needle' AND c.status='merged'").fetchall()
        self.assertEqual([(m["sense_key"], m["merged_into"]) for m in merged], [("medical_injection", "sewing_tool")])
        # bank: money and river do not share translations -> both stay
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM sense_candidates c JOIN words w USING(word_id) "
                                      "WHERE w.lemma='bank' AND c.status='merged'").fetchone()[0], 0)

        senses = {r["sense_key"]: r for r in conn.execute(
            "SELECT s.* FROM senses s JOIN words w USING(word_id) WHERE w.lemma='bank'")}
        self.assertEqual(set(senses), {"money_institution", "river_side"})
        self.assertEqual((senses["river_side"]["cefr"], senses["river_side"]["cefr_disputed"]), ("B1", 1))
        self.assertEqual(senses["river_side"]["pos"], "noun")
        # every approved sense has a concept
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM senses WHERE concept_id IS NULL").fetchone()[0], 0)
        ck = conn.execute("SELECT c.concept_key FROM concepts c JOIN senses s USING(concept_id) "
                          "WHERE s.sense_key='money_institution'").fetchone()[0]
        self.assertEqual(ck, "en.bank.money_institution")

        # right: adjective + adverb proposals of the same meaning -> ONE sense, POS first in the list
        right = conn.execute("SELECT s.sense_key, s.pos FROM senses s JOIN words w USING(word_id) "
                             "WHERE w.lemma='right'").fetchall()
        self.assertEqual([tuple(r) for r in right], [("direction_side", "adjective")])

        def tr(key):
            return {(r["text"], r["is_primary"]) for r in conn.execute(
                "SELECT t.* FROM translations t JOIN senses s USING(sense_id) WHERE s.sense_key=? AND t.lang='tr'", (key,))}
        self.assertEqual(tr("money_institution"), {("banka", 1)})          # agreement after normalisation
        self.assertEqual(tr("river_side"), {("nehir kenarı", 1), ("kıyı", 0)})  # both prefer "nehir kenarı"

        plate_def = conn.execute("SELECT d.text FROM definitions d JOIN senses s USING(sense_id) JOIN words w "
                                 "USING(word_id) WHERE w.lemma='plate'").fetchone()[0]
        self.assertNotIn("plate", plate_def)                                # deterministic retry fixed it
        bank_def = conn.execute("SELECT d.text FROM definitions d JOIN senses s USING(sense_id) "
                                "WHERE s.sense_key='money_institution'").fetchone()[0]
        self.assertNotIn("banking", bank_def)                               # word-family retry (hint safety)
        river = conn.execute("SELECT decided_by FROM definitions d JOIN senses s USING(sense_id) "
                             "WHERE s.sense_key='river_side'").fetchone()[0]
        self.assertEqual(river, "audit_retry")
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM examples WHERE form_used IS NULL").fetchone()[0], 0)

        # a second run pays nothing and changes nothing
        before = conn.execute("SELECT COUNT(*) FROM llm_calls").fetchone()[0]
        conn.close()
        conn = self.run_pipeline()
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM llm_calls").fetchone()[0], before)

        text, csv_path = build_report(self.cfg, conn)
        self.assertIn("GENEL", text)
        self.assertNotIn("EKSİK ÖLÇÜT", text)
        self.assertTrue(csv_path.exists())

        # review: accept 'late' with A1, then the next run fills its content
        export_review(self.cfg)
        path = next((self.tmp / "review").glob("review_*.csv"))
        from wabeely.csvio import read_dicts
        rows = read_dicts(path)
        self.assertEqual([r["lemma"] for r in rows], ["late"])
        rows[0]["decision"] = "accept"
        rows[0]["cefr"] = "A1"
        with open(path, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]), delimiter=";")
            w.writeheader()
            w.writerows(rows)
        conn.close()
        import_review(self.cfg, str(path))
        conn = self.run_pipeline()
        late = conn.execute("SELECT s.sense_id, s.pos, s.concept_id, st.status FROM senses s JOIN words w USING(word_id) "
                            "JOIN stage_status st ON st.entity='sense' AND st.entity_id=s.sense_id AND st.stage='content' "
                            "WHERE w.lemma='late'").fetchone()
        self.assertEqual(late["status"], "done")
        self.assertEqual(late["pos"], "adjective")
        self.assertIsNotNone(late["concept_id"])
        self.assertEqual(conn.execute("SELECT text FROM translations WHERE sense_id=? AND is_primary=1",
                                      (late["sense_id"],)).fetchone()[0], "geç")
        conn.close()
        self.check_export()

    def check_export(self):
        import sqlite3

        self.assertEqual(run_export(self.cfg), 0)
        path = self.cfg.path("content_db")
        c = sqlite3.connect(path)
        c.row_factory = sqlite3.Row
        self.assertEqual(c.execute("PRAGMA integrity_check").fetchone()[0], "ok")
        self.assertEqual(c.execute("PRAGMA foreign_key_check").fetchall(), [])
        meta = dict(c.execute("SELECT key, value FROM meta").fetchall())
        self.assertEqual(meta["content_schema_version"], "2")
        words = {r["lemma"]: r for r in c.execute("SELECT * FROM words")}
        self.assertEqual(set(words), {"bank", "late", "plate", "right", "needle", "derby"})
        self.assertEqual(words["bank"]["play_form"], "BANK")
        bank = c.execute("SELECT s.* FROM senses s JOIN words w USING(word_id) WHERE w.lemma='bank' "
                         "AND s.sense_key='money_institution'").fetchone()
        hints = {(h["hint_type"], h["lang"]): h for h in c.execute("SELECT * FROM hints WHERE sense_id=?", (bank["sense_id"],))}
        self.assertEqual(set(hints), {("definition", "en"), ("translation", "tr"), ("cloze", "en")})
        self.assertEqual(hints[("translation", "tr")]["text"], "banka")
        self.assertEqual(hints[("translation", "tr")]["gives_away"], 1)     # banka ~ BANK
        self.assertIn("____", hints[("cloze", "en")]["text"])
        self.assertNotIn("bank", hints[("cloze", "en")]["text"].lower())
        order = [r[0] for r in c.execute("SELECT hint_type FROM hint_types ORDER BY default_order")]
        self.assertEqual(order, ["definition", "cloze", "native_definition", "native_example", "translation"])
        # summary popup query: native translation + target example per puzzle word
        row = c.execute("""SELECT t.text, e.text FROM senses s JOIN translations t ON t.sense_id=s.sense_id
                           AND t.native_lang='tr' AND t.rank=1 JOIN examples e ON e.sense_id=s.sense_id AND e.rank=1
                           WHERE s.sense_id=?""", (bank["sense_id"],)).fetchone()
        self.assertEqual(row[0], "banka")
        ids_before = {r["sense_key"]: r["sense_id"] for r in c.execute("SELECT sense_key, sense_id FROM senses")}
        c.close()
        # IDs are permanent across exports
        self.assertEqual(run_export(self.cfg), 0)
        c = sqlite3.connect(path)
        ids_after = {r[0]: r[1] for r in c.execute("SELECT sense_key, sense_id FROM senses")}
        c.close()
        self.assertEqual(ids_before, ids_after)
        self.assertTrue((self.tmp / "dist/content_summary.txt").exists())
        self.assertTrue((self.tmp / "data/id_registry.tsv").exists())
        # export.levels: senses outside the listed levels are left out (river_side is B1)
        self.cfg.raw.setdefault("export", {})["levels"] = ["A1"]
        self.assertEqual(run_export(self.cfg), 0)
        c = sqlite3.connect(path)
        keys = {r[0] for r in c.execute("SELECT sense_key FROM senses")}
        levels = {r[0] for r in c.execute("SELECT cefr FROM senses")}
        c.close()
        self.assertNotIn("river_side", keys)
        self.assertEqual(levels, {"A1"})
        self.cfg.raw["export"]["levels"] = None


if __name__ == "__main__":
    unittest.main()


class Redo(PipelineE2E):
    test_full_flow = None

    def test_apply_fixes(self):
        """Claude review corrections (decision 55): checked, applied, logged, idempotent, exported."""
        import json
        import sqlite3

        from wabeely.fixes import apply_fixes

        self.run_pipeline().close()
        fixes = [
            {"key": "bank:money_institution", "field": "definition", "new_value": "a business that keeps and lends money",
             "severity": "improvement", "reason": "simpler"},
            {"key": "bank:money_institution", "field": "definition", "new_value": "a place for banking",
             "severity": "error", "reason": "bad fix: word family"},
            {"key": "bank:river_side", "field": "example", "new_value": "We had a picnic on the grassy bank.",
             "form_used": "bank", "severity": "error", "reason": "unnatural"},
            {"key": "bank:river_side", "field": "example", "new_value": "The bank of the river and the bank were wet.",
             "form_used": "bank", "severity": "error", "reason": "bad fix: word twice"},
            {"key": "bank:river_side", "field": "translation", "new_value": "kıyı",
             "alternatives": ["nehir kenarı", "Kıyı"], "severity": "improvement", "reason": "shorter"},
            {"key": "bank:river_side", "field": "cefr", "new_value": "A2", "severity": "error", "reason": "too high"},
            {"key": "derby:local_match", "field": "drop_sense", "new_value": "", "severity": "error", "reason": "test"},
            {"key": "nope:missing", "field": "definition", "new_value": "x", "severity": "error", "reason": "no sense"},
        ]
        path = self.tmp / "fixes.jsonl"
        path.write_text("\n".join(json.dumps(f, ensure_ascii=False) for f in fixes) + "\n", encoding="utf-8")
        st = apply_fixes(self.cfg, path)
        self.assertEqual((st["applied"], st["rejected"], st["not_found"]), (5, 2, 1))
        conn = db.connect(self.cfg.path("pipeline_db"))
        q = lambda sql, *a: conn.execute(sql, a).fetchall()  # noqa: E731
        sid = q("SELECT s.sense_id, s.cefr FROM senses s JOIN words w USING(word_id) "
                "WHERE w.lemma='bank' AND s.sense_key='river_side'")[0]
        self.assertEqual(sid["cefr"], "A2")
        self.assertEqual([tuple(r) for r in q("SELECT text, is_primary, decided_by FROM translations WHERE sense_id=? "
                                               "ORDER BY is_primary DESC, rowid", sid["sense_id"])],
                         [("kıyı", 1, "claude_review"), ("nehir kenarı", 0, "claude_review")])
        self.assertEqual(q("SELECT text, form_used FROM examples WHERE sense_id=?", sid["sense_id"])[0]["text"],
                         "We had a picnic on the grassy bank.")
        self.assertEqual(q("SELECT COUNT(*) FROM senses s JOIN words w USING(word_id) WHERE w.lemma='derby'")[0][0], 0)
        self.assertEqual(q("SELECT status, decided_by FROM sense_candidates c JOIN words w USING(word_id) "
                           "WHERE w.lemma='derby' AND c.sense_key='local_match'")[0]["decided_by"], "claude_review")
        log = {(r["field"], r["status"]) for r in q("SELECT field, status FROM manual_fixes")}
        self.assertIn(("definition", "rejected"), log)
        self.assertIn(("drop_sense", "applied"), log)
        conn.close()
        # idempotent: the same file again changes nothing
        st2 = apply_fixes(self.cfg, path)
        self.assertEqual((st2["applied"], st2["skipped"]), (0, 4))
        # export picks the fixes up
        from wabeely.export import run_export
        self.assertEqual(run_export(self.cfg), 0)
        c = sqlite3.connect(self.cfg.path("content_db"))
        d = c.execute("SELECT d.text FROM definitions d JOIN senses s USING(sense_id) JOIN words w USING(word_id) "
                      "WHERE w.lemma='bank' AND s.sense_key='money_institution'").fetchone()[0]
        words = {r[0] for r in c.execute("SELECT lemma FROM words")}
        c.close()
        self.assertEqual(d, "a business that keeps and lends money")
        self.assertNotIn("derby", words)

    def test_redo_regenerates(self):
        conn = self.run_pipeline()
        n_senses = conn.execute("SELECT COUNT(*) FROM senses").fetchone()[0]
        calls = conn.execute("SELECT COUNT(*) FROM llm_calls").fetchone()[0]
        conn.close()
        rc = run_ai(self.cfg, limit=None, yes=True, providers=self.providers, redo=True)
        self.assertEqual(rc, 0)
        conn = db.connect(self.cfg.path("pipeline_db"))
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM senses").fetchone()[0], n_senses)
        # same prompts -> everything from cache, nothing paid twice
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM llm_calls").fetchone()[0], calls)
        conn.close()
