"""End-to-end dry run for the new targets (decisions 60–63): ingest from a candidates list → senses (v6/v5)
→ content (v4, gender, highlight) → translations into the four native languages. Fake providers: no network."""

import json
import shutil
import tempfile
import unittest
from pathlib import Path

import yaml

from wabeely import db
from wabeely.config import PROJECT_ROOT, load_config
from wabeely.ingest import run_ingest
from wabeely.llm import FakeProvider, provider_spec
from wabeely.stages.run import run_ai

HEADER = "lemma\tanchor_cefr\tbridge_cefr\tfreq_cefr\tfreq_rank\tpos\tgender\tplay_len\tsources\tflags\tkeep\ttier\ten_senses\n"

DATA = {
    "tr": {
        "rows": [("kitap", "A1", "noun", ""), ("gelmek", "A1", "verb", ""), ("yardım etmek", "A2", "", "")],
        "senses": {"kitap": ("book_object", "noun", "a set of printed pages bound together"),
                   "gelmek": ("move_here", "verb", "to move towards the speaker"),
                   "yardım etmek": ("give_help", "verb", "to make something easier for someone")},
        "content": {
            "kitap": ("okumak için sayfaları bir araya getirilmiş basılı eser", "Masada okunmamış bir kitap duruyor.", "kitap", ""),
            "gelmek": ("bir yerden konuşanın bulunduğu yere doğru hareket etmek", "Dün akşam eve çok geç geldim.", "geldim", ""),
            "yardım etmek": ("birinin işini kolaylaştırmak", "Dün arkadaşıma ödevinde yardım ettim.", "yardım ettim", ""),
        },
        "translations": {"kitap": {"en": "book", "de": "Buch", "es": "libro", "fr": "livre"},
                         "gelmek": {"en": "to come", "de": "kommen", "es": "venir", "fr": "venir"},
                         "yardım etmek": {"en": "to help", "de": "helfen", "es": "ayudar", "fr": "aider"}},
    },
    "de": {
        "rows": [("Tisch", "A1", "noun", "m"), ("Lampe", "A1", "noun", "f"), ("schlafen", "A1", "verb", "")],
        "senses": {"Tisch": ("table_furniture", "noun", "a piece of furniture with a flat top"),
                   "Lampe": ("light_device", "noun", "a device that gives light"),
                   "schlafen": ("rest_sleep", "verb", "to rest with eyes closed")},
        "content": {
            # the model says "f" for Tisch: the hint (Wikidata + articles) says "m" → review entry "gender"
            "Tisch": ("ein Möbelstück mit einer flachen Platte zum Essen", "Wir essen jeden Abend am großen Tisch.", "Tisch", "f"),
            "Lampe": ("ein Gerät, das in der Nacht Licht gibt", "Mach bitte die Lampe im Flur aus.", "Lampe", "f"),
            "schlafen": ("sich mit geschlossenen Augen ausruhen", "Das Baby hat die ganze Nacht ruhig geschlafen.", "geschlafen", ""),
        },
        "translations": {"Tisch": {"en": "table", "tr": "masa", "es": "mesa", "fr": "table"},
                         "Lampe": {"en": "lamp", "tr": "lamba", "es": "lámpara", "fr": "lampe"},
                         "schlafen": {"en": "to sleep", "tr": "uyumak", "es": "dormir", "fr": "dormir"}},
    },
}


def make_responder(target: str):
    d = DATA[target]

    def responder(prompt: str, v: dict, role: str) -> dict:
        lemma = v.get("lemma")
        if prompt == "senses_propose":
            assert "fingerprint_langs_text" in v and "example_output" in v, "v6 variables missing"
            key, pos, gloss = d["senses"][lemma]
            fp = [{"lang": l, "word": w} for l, w in d["translations"][lemma].items()]
            return {"unsuitable": False, "unsuitable_reason": "",
                    "senses": [{"sense_key": key, "pos": pos, "gloss": gloss, "fingerprint": fp}]}
        if prompt == "senses_vote":
            assert "cefr_guide" in v
            return {"votes": [{"sense_key": c["sense_key"], "keep": True, "cefr": "A1", "game_eligible": True,
                               "commonness_rank": i + 1, "reason": "r"} for i, c in enumerate(v["candidates"])]}
        if prompt == "content_generate":
            assert "definition_rules" in v and "gender_rule" in v
            de, ex, fu, g = d["content"][lemma]
            return {"definition": de, "example": ex, "form_used": fu, "gender": g}
        if prompt == "content_audit":
            return {"passed": True, "checks": {k: True for k in [
                "definition_matches_sense", "definition_avoids_lemma", "example_matches_sense", "example_level_ok",
                "example_not_definition", "natural_and_grammatical", "no_sensitive_content", "gender_ok"]},
                "feedback": ""}
        if prompt == "translate":
            assert "native_examples" in v and v["native_lang_name"]
            code = {"English": "en", "Turkish": "tr", "German": "de", "Spanish": "es", "French": "fr"}[v["native_lang_name"]]
            return {"translation": d["translations"][lemma][code], "alternatives": []}
        raise AssertionError(f"unexpected prompt {prompt}")
    return responder


class MultiTargetE2E(unittest.TestCase):
    def run_target(self, target: str, natives: list[str] | None = None):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        shutil.copytree(PROJECT_ROOT / "languages", tmp / "languages")
        shutil.copytree(PROJECT_ROOT / "prompts", tmp / "prompts")
        cand = tmp / "data/derived/candidates"
        cand.mkdir(parents=True)
        lines = [HEADER] + [f"{l}\t{lv}\t{lv}\t{lv}\t10\t{pos}\t{g}\t5\tbridge\t\t1\tcore\t\n"
                            for l, lv, pos, g in DATA[target]["rows"]]
        (cand / f"{target}.tsv").write_text("".join(lines), encoding="utf-8")
        raw = yaml.safe_load((PROJECT_ROOT / "config.yaml").read_text(encoding="utf-8"))
        raw["run"]["concurrency"] = 1
        (tmp / "config.yaml").write_text(yaml.safe_dump(raw, allow_unicode=True), encoding="utf-8")
        cfg = load_config(tmp / "config.yaml", root=tmp, target=target)
        if natives:
            cfg.raw["languages"]["natives"] = natives
        conn = db.connect(cfg.path("pipeline_db"))
        run_ingest(cfg, conn)
        conn.close()
        providers = {r: FakeProvider(provider_spec(cfg, r), make_responder(target)) for r in ("deepseek", "openai", "arbiter")}
        self.assertEqual(run_ai(cfg, limit=None, yes=True, providers=providers), 0)
        return cfg, db.connect(cfg.path("pipeline_db"))

    def common_checks(self, cfg, conn, target):
        st = dict(conn.execute("SELECT status, COUNT(*) FROM stage_status WHERE entity='sense' AND stage='content' "
                               "GROUP BY 1").fetchall())
        self.assertEqual(st, {"done": 3}, st)
        versions = {r[0]: r[1] for r in conn.execute("SELECT DISTINCT prompt_name, prompt_version FROM llm_calls")}
        de = target in ("de", "es", "fr")   # decisions 68, 78, 80: German, Spanish and French use the versions with worked examples
        self.assertEqual(versions["senses_propose"], "v7" if de else "v6")
        self.assertEqual(versions["senses_vote"], "v7" if de else "v6")
        self.assertEqual(versions["content_generate"], "v5" if de else "v4")
        self.assertEqual(versions["content_audit"], "v5" if de else "v4")
        self.assertEqual(versions["translate"], "v5" if de else "v4")
        natives = {r[0] for r in conn.execute("SELECT DISTINCT lang FROM translations")}
        self.assertEqual(natives, set(cfg.native_langs))
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM translations WHERE is_primary=1").fetchone()[0], 12)
        for text, a, b, fu in conn.execute("SELECT text, highlight_start, highlight_end, form_used FROM examples"):
            self.assertIsNotNone(a, text)
            self.assertEqual(text[a:b], fu, text)

    def test_turkish(self):
        cfg, conn = self.run_target("tr")
        self.common_checks(cfg, conn, "tr")
        pos = {r[0]: r[1] for r in conn.execute("SELECT w.lemma, s.pos FROM senses s JOIN words w USING(word_id)")}
        self.assertEqual(pos["yardım etmek"], "verb")              # "unknown" in the list → model's choice
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM senses WHERE grammar IS NOT NULL").fetchone()[0], 0)
        conn.close()

    def test_new_native_added_later(self):
        """decision 65: a run with --natives en, then a run with en + tr → only the Turkish translations are
        made; definitions / examples are not regenerated."""
        tmp_cfg, conn = self.run_target("de", natives=["en"])
        n_gen = conn.execute("SELECT COUNT(*) FROM llm_calls WHERE prompt_name='content_generate'").fetchone()[0]
        self.assertEqual({r[0] for r in conn.execute("SELECT DISTINCT lang FROM translations")}, {"en"})
        conn.close()
        tmp_cfg.raw["languages"]["natives"] = ["en", "tr"]
        providers = {r: FakeProvider(provider_spec(tmp_cfg, r), make_responder("de")) for r in ("deepseek", "openai", "arbiter")}
        self.assertEqual(run_ai(tmp_cfg, limit=None, yes=True, providers=providers), 0)
        conn = db.connect(tmp_cfg.path("pipeline_db"))
        self.assertEqual({r[0] for r in conn.execute("SELECT DISTINCT lang FROM translations")}, {"en", "tr"})
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM translations WHERE lang='tr' AND is_primary=1").fetchone()[0], 3)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM llm_calls WHERE prompt_name='content_generate'").fetchone()[0], n_gen)
        conn.close()

    def test_german_gender(self):
        cfg, conn = self.run_target("de")
        self.common_checks(cfg, conn, "de")
        g = {r[0]: json.loads(r[1]) if r[1] else None for r in conn.execute(
            "SELECT w.lemma, s.grammar FROM senses s JOIN words w USING(word_id)")}
        self.assertEqual(g["Lampe"], {"gender": "f"})
        self.assertIsNone(g["schlafen"])
        rq = conn.execute("SELECT kind, payload FROM review_queue WHERE kind='gender'").fetchall()
        self.assertEqual(len(rq), 1)
        p = json.loads(rq[0]["payload"])
        self.assertEqual((p["lemma"], p["model"], p["hint"]), ("Tisch", "f", "m"))
        # decision 69: review fixes for the second native language and for the gender
        from wabeely.fixes import apply_fixes
        keys = {r[0]: r[1] for r in conn.execute("SELECT w.lemma, s.sense_key FROM senses s JOIN words w USING(word_id)")}
        conn.close()
        path = Path(cfg.path("pipeline_db")).parent / "fixes_de.jsonl"
        fixes = [
            {"key": f"Tisch:{keys['Tisch']}", "field": "gender", "new_value": "m", "severity": "error", "reason": "der Tisch"},
            {"key": f"Lampe:{keys['Lampe']}", "field": "translation_tr", "new_value": "lamba",
             "alternatives": ["abajur"], "severity": "improvement", "reason": "t"},
            {"key": f"schlafen:{keys['schlafen']}", "field": "gender", "new_value": "n", "severity": "error", "reason": "x"},
        ]
        path.write_text("\n".join(json.dumps(f, ensure_ascii=False) for f in fixes) + "\n", encoding="utf-8")
        st = apply_fixes(cfg, path)
        self.assertEqual((st["applied"], st["rejected"]), (2, 1))        # gender on a verb is refused
        conn = db.connect(cfg.path("pipeline_db"))
        g = dict(conn.execute("SELECT w.lemma, s.grammar FROM senses s JOIN words w USING(word_id)").fetchall())
        self.assertEqual(json.loads(g["Tisch"]), {"gender": "m"})
        tr = [r[0] for r in conn.execute("SELECT t.text FROM translations t JOIN senses s USING(sense_id) JOIN words w "
                                         "USING(word_id) WHERE w.lemma='Lampe' AND t.lang='tr' ORDER BY t.is_primary DESC, t.rowid")]
        self.assertEqual(tr, ["lamba", "abajur"])
        conn.close()

    def test_pos_fix(self):
        # decision 81: a noun tagged as another POS gets pos + gender in one file (gender line first on purpose)
        from wabeely.fixes import apply_fixes
        cfg, conn = self.run_target("de")
        keys = {r[0]: r[1] for r in conn.execute("SELECT w.lemma, s.sense_key FROM senses s JOIN words w USING(word_id)")}
        conn.close()
        path = Path(cfg.path("pipeline_db")).parent / "fixes_pos.jsonl"
        fixes = [
            {"key": f"schlafen:{keys['schlafen']}", "field": "gender", "new_value": "n", "severity": "error", "reason": "x"},
            {"key": f"schlafen:{keys['schlafen']}", "field": "pos", "new_value": "noun", "severity": "error", "reason": "x"},
            {"key": f"Lampe:{keys['Lampe']}", "field": "pos", "new_value": "adjective", "severity": "error", "reason": "x"},
            {"key": f"Tisch:{keys['Tisch']}", "field": "pos", "new_value": "nomen", "severity": "error", "reason": "x"},
        ]
        path.write_text("\n".join(json.dumps(f, ensure_ascii=False) for f in fixes) + "\n", encoding="utf-8")
        st = apply_fixes(cfg, path)
        self.assertEqual((st["applied"], st["rejected"]), (3, 1))        # unknown POS is refused
        conn = db.connect(cfg.path("pipeline_db"))
        rows = {r[0]: (r[1], r[2]) for r in conn.execute(
            "SELECT w.lemma, s.pos, s.grammar FROM senses s JOIN words w USING(word_id)")}
        self.assertEqual((rows["schlafen"][0], json.loads(rows["schlafen"][1])), ("noun", {"gender": "n"}))
        self.assertEqual(rows["Lampe"], ("adjective", None))           # no longer a noun: the gender goes
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM manual_fixes WHERE field='pos' AND status='applied'")
                         .fetchone()[0], 2)
        conn.close()
        st = apply_fixes(cfg, path)                                    # after run --redo: the same file again
        self.assertEqual((st["applied"], st["skipped"]), (0, 3))


if __name__ == "__main__":
    unittest.main()
