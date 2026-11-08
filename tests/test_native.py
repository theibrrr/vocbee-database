"""Decision 90: native-language definition + example — fingerprint, free checks, apply-fixes fields, export."""

import json
import sqlite3
import unittest

from wabeely import db, native
from wabeely.config import load_config
from wabeely.export_multi import run_export_multi
from wabeely.fixes import apply_fixes
from wabeely.lang import load_language
import test_export_multi as tem   # not imported by name: unittest would run its test here too


class NativeChecks(unittest.TestCase):
    tr = load_language("tr")
    en = load_language("en")
    fr = load_language("fr")

    def test_cloze_prefers_form_used_phrase(self):
        # v4 pilot: the analyser also blanked "Kaleci" (a derived word) and split "en quelque sorte"
        self.assertEqual(native.cloze_text("Kaleci, şutu kale çizgisinde durdurdu.", "tr", ["kale"], "kale"),
                         "Kaleci, şutu ____ çizgisinde durdurdu.")
        self.assertEqual(native.cloze_text("En quelque sorte, cette décision a tout changé.", "fr",
                                           ["en quelque sorte"], "En quelque sorte"),
                         "____, cette décision a tout changé.")
        self.assertEqual(native.cloze_text("Kızım artık ona kadar sayabiliyor.", "tr", ["on"], "ona"),
                         "Kızım artık ____ kadar sayabiliyor.")

    def test_definition_leak_and_copy(self):
        ok = native.check_native_definition("yemek yemek ya da çalışmak için kullanılan düz yüzeyli eşya", native=self.tr,
                                            pos="noun", translations=["masa"], target_lemma="Tisch")
        self.assertEqual(ok, [])
        leak = native.check_native_definition("üzerinde yemek yenen masa türü", native=self.tr, pos="noun",
                                              translations=["masa"], target_lemma="Tisch")
        self.assertTrue(any("equivalent 'masa'" in p for p in leak), leak)
        alt = native.check_native_definition("someone who works on a ship", native=self.en, pos="noun",
                                             translations=["sailor", "seaman"], target_lemma="denizci")
        self.assertEqual(alt, [])
        # decision 92: an alternative may appear (frapper: "vurmak"); a single word of a multiword primary too
        alt = native.check_native_definition("a seaman who works on a ship", native=self.en, pos="noun",
                                             translations=["sailor", "seaman"], target_lemma="denizci")
        self.assertEqual(alt, [])
        self.assertEqual(native.check_native_definition("líquido de color que se pone en las uñas", native=load_language("es"),
                                                        pos="noun", translations=["esmalte de uñas"], target_lemma="oje"), [])
        self.assertTrue(native.check_native_definition("un esmalte para las uñas", native=load_language("es"), pos="noun",
                                                       translations=["esmalte de uñas"], target_lemma="oje"))
        copy = native.check_native_definition("a piece of furniture with a flat top", native=self.en, pos="noun",
                                              translations=["table"], target_lemma="table",
                                              target_definition="A piece of furniture with a flat top.")
        self.assertIn("definition is a copy of the target-language definition", copy)

    def test_definition_form_and_length(self):
        p = native.check_native_definition("move towards the place where the speaker is", native=self.en, pos="verb",
                                           translations=["to come"], target_lemma="gelmek")
        self.assertTrue(any("to" in x for x in p), p)                          # English verb definitions start with "to"
        long = native.check_native_definition(" ".join(["kelime"] * 16), native=self.tr, pos="noun",
                                              translations=["masa"], target_lemma="Tisch")
        self.assertTrue(any("16 words" in x for x in long))
        self.assertEqual(native.check_native_definition("", native=self.tr, pos="noun", translations=["masa"],
                                                        target_lemma="Tisch"), ["native definition is empty"])

    def test_wrong_language(self):
        p = native.check_native_definition("a piece of furniture with a flat top for the meals", native=self.tr,
                                           pos="noun", translations=["masa"], target_lemma="Tisch")
        self.assertIn("the text looks like en, not tr", p)

    def test_example_contains_equivalent(self):
        self.assertEqual(native.check_native_example("She came home very late last night.", native=self.en,
                                                     translations=["to come"]), [])   # "to" of the dictionary form
        p = native.check_native_example("She arrived home very late last night.", native=self.en, translations=["to come"])
        self.assertTrue(any("primary equivalent 'to come'" in x for x in p), p)
        # an alternative is fine; Sol must not bring a word of its own (decision 90)
        self.assertEqual(native.check_native_example("The old seaman told us a long story.", native=self.en,
                                                     translations=["sailor", "seaman"]), [])
        self.assertEqual(native.check_native_example("Une chauve-souris dormait dans le grenier.", native=self.fr,
                                                     translations=["chauve-souris"]), [])
        copy = native.check_native_example("Wir essen jeden Abend am großen Tisch.", native=load_language("de"),
                                           translations=["Tisch"], target_example="Wir essen jeden Abend am großen Tisch.")
        self.assertIn("example is a copy of the target-language example", copy)
        # accent change and German separable verbs through form_used (decision 92)
        self.assertEqual(native.check_native_example("L'armée a conquis l'île après des mois de combats.", native=self.fr,
                                                     translations=["conquérir"], form_used="conquis"), [])
        self.assertEqual(native.check_native_example("Le logiciel intègre des données de plusieurs systèmes.",
                                                     native=self.fr, translations=["intégrer"], form_used="intègre"), [])
        self.assertEqual(native.check_native_example("I had a chocolate éclair with my coffee.", native=self.en,
                                                     translations=["éclair"]), [])
        de, es = load_language("de"), load_language("es")
        self.assertEqual(native.check_native_example("Seit Januar hat sie die Position der Direktorin inne.", native=de,
                                                     translations=["innehaben"], form_used="hat ... inne"), [])
        self.assertEqual(native.check_native_example("Die beiden Ärzte wechseln sich jede Woche ab.", native=de,
                                                     translations=["sich abwechseln"], form_used="wechseln sich ab"), [])
        self.assertEqual(native.check_native_definition("darle a algo una forma arqueada", native=es, pos="verb",
                                                        translations=["curvar"], target_lemma="krümmen"), [])
        short = native.check_native_example("Masa büyük.", native=self.tr, translations=["masa"], length=(4, 10))
        self.assertTrue(any("2 words" in x for x in short))

    def test_grammar_words_are_unverifiable(self):
        for t, lang in (("-e", "tr"), ("-ebilmek", "tr"), ("…mesin diye", "tr"), ("du / de la / des", "fr"),
                        ("aussi… que", "fr"), ("de", "fr"), ("to", "en")):
            self.assertTrue(native.unverifiable([t], lang), t)
        for t, lang in (("su", "tr"), ("ev", "tr"), ("eau", "fr"), ("to come", "en"), ("(bir şeyi) atmak", "tr")):
            self.assertFalse(native.unverifiable([t], lang), t)
        # no equivalent to look for: the example passes the check and the record goes to Claude
        self.assertEqual(native.check_native_example("Yarın sabah okula gideceğim.", native=self.tr,
                                                     translations=["-e"], length=(4, 10)), [])

    def test_fingerprint(self):
        a = native.fingerprint("a device that gives light", "Mach die Lampe aus.", "noun", ["lamba"])
        self.assertEqual(a, native.fingerprint(" a device that  gives light", "Mach die Lampe aus.", "noun", ["lamba"]))
        self.assertNotEqual(a, native.fingerprint("a device that gives light", "Mach die Lampe aus.", "noun", ["ışık"]))
        self.assertNotEqual(a, native.fingerprint("a device that gives light", "Mach die Lampe aus.", "verb", ["lamba"]))
        self.assertNotEqual(a, native.fingerprint("a device that gives light", "Mach die Lampe aus.", "noun",
                                                  ["lamba", "ışık"]))
        self.assertEqual(native.native_example_id(42, "tr"), 2_000_000_042)

    def test_tidy(self):
        self.assertEqual(native.tidy("Düz yüzeyli eşya.", "tr"), "düz yüzeyli eşya")
        self.assertEqual(native.tidy("Möbelstück mit einer Platte.", "de"), "Möbelstück mit einer Platte")


class NativePipeline(tem.ExportMulti):
    """On the two-target fixture of test_export_multi: the de pipeline gets Turkish texts for Lampe."""

    def de(self):
        cfg = load_config(self.tmp / "config.yaml", root=self.tmp, target="de")
        conn = db.connect(cfg.path("pipeline_db"))
        sid = conn.execute("SELECT s.sense_id FROM senses s JOIN words w USING(word_id) WHERE w.lemma='Lampe'").fetchone()[0]
        return cfg, conn, sid

    def test_one_content_db(self):        # (inherited test runs in test_export_multi)
        pass

    def test_record_export_stale(self):
        cfg, conn, sid = self.de()
        with conn:
            native.record(conn, sid, "de", "tr", definition="karanlıkta ışık veren elektrikli araç",
                          example="Yatmadan önce koridordaki lambayı söndür.", form_used="lambayı", decided_by="test")
        self.assertIsNotNone(native.current(conn, sid, "de", "tr"))
        conn.close()
        self.assertEqual(run_export_multi(self.cfg), 0)
        c = sqlite3.connect(self.tmp / "dist/content.db")
        h = dict(c.execute("SELECT h.hint_type, h.text FROM hints h JOIN senses s USING(sense_id) JOIN words w "
                           "USING(word_id) WHERE w.lemma='Lampe' AND h.lang='tr'"))
        self.assertEqual(h["native_definition"], "karanlıkta ışık veren elektrikli araç")
        self.assertEqual(h["native_cloze"], "Yatmadan önce koridordaki ____ söndür.")   # decision 96
        eid, text, a, b = c.execute("SELECT e.example_id, e.text, e.highlight_start, e.highlight_end FROM examples e "
                                    "JOIN senses s USING(sense_id) JOIN words w USING(word_id) "
                                    "WHERE e.lang='tr' AND w.lang='de'").fetchone()
        self.assertEqual(text[a:b], "lambayı")
        self.assertGreater(eid, native.NATIVE_EXAMPLE_BASE)
        self.assertEqual(c.execute("SELECT count(*) FROM definitions d JOIN senses s USING(sense_id) JOIN words w "
                                   "USING(word_id) WHERE d.lang='tr' AND w.lang='de'").fetchone()[0], 1)
        self.assertEqual(c.execute("PRAGMA foreign_key_check").fetchall(), [])
        c.close()
        summary = (self.tmp / "dist/content_summary.txt").read_text(encoding="utf-8")
        self.assertIn("tr → de: yazılan 1, eksik 2, eskimiş 0, işaretli 0", summary)

        # the Turkish equivalent changes → stale: left out of the export, listed for a new run
        cfg, conn, sid = self.de()
        with conn:
            conn.execute("UPDATE translations SET text='abajur' WHERE sense_id=? AND lang='tr'", (sid,))
        self.assertIsNone(native.current(conn, sid, "de", "tr"))
        self.assertEqual(native.stale_or_missing(conn, "de", ["tr"])["tr"]["stale"], [sid])
        conn.close()
        self.assertEqual(run_export_multi(self.cfg), 0)
        c = sqlite3.connect(self.tmp / "dist/content.db")
        self.assertEqual(c.execute("SELECT count(*) FROM hints WHERE hint_type LIKE 'native%'").fetchone()[0], 0)
        c.close()
        self.assertIn("tr → de: yazılan 0, eksik 2, eskimiş 1", (self.tmp / "dist/content_summary.txt").read_text(encoding="utf-8"))

    def test_apply_fixes_native_fields(self):
        cfg, conn, sid = self.de()
        with conn:
            native.record(conn, sid, "de", "tr", definition="ışık veren araç", example="Koridordaki lambayı söndür lütfen.",
                          form_used="lambayı", decided_by="sol", flag="ambiguous", flag_reason="test")
        conn.close()
        path = self.tmp / "fixes.jsonl"
        rows = [
            {"key": "Lampe:light_device", "field": "definition_tr", "new_value": "Karanlıkta ışık veren elektrikli araç."},
            {"key": "Lampe:light_device", "field": "example_tr", "new_value": "Bu lamba odayı aydınlatmaya yetmiyor."},
            {"key": "Lampe:light_device", "field": "definition_en", "new_value": "a lamp that gives light"},
        ]
        path.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows), encoding="utf-8")
        st = apply_fixes(cfg, path)
        self.assertEqual((st["applied"], st["rejected"]), (2, 1), st["rejected_list"])   # definition_en leaks 'lamp'
        conn = db.connect(cfg.path("pipeline_db"))
        cur = native.current(conn, sid, "de", "tr")
        self.assertEqual(cur["definition"], "karanlıkta ışık veren elektrikli araç")
        self.assertIsNone(cur["flag"])                                         # reviewed: the flag is gone
        # the equivalent changes: a definition fix alone may not stamp the stale example as current
        with conn:
            conn.execute("UPDATE translations SET text='abajur' WHERE sense_id=? AND lang='tr'", (sid,))
        conn.close()
        path.write_text(json.dumps({"key": "Lampe:light_device", "field": "definition_tr",
                                    "new_value": "odayı aydınlatan elektrikli araç"}, ensure_ascii=False), encoding="utf-8")
        st = apply_fixes(cfg, path)
        self.assertEqual(st["rejected"], 1)
        self.assertIn("stale or missing", st["rejected_list"][0])

    def test_stale_native_acceptance_preserves_actual_old_texts(self):
        cfg, conn, sid = self.de()
        old_definition = 'karanlıkta ışık veren elektrikli araç'
        old_example = 'Yatmadan önce koridordaki lambayı söndür.'
        with conn:
            native.record(conn, sid, 'de', 'tr', definition=old_definition,
                          example=old_example, form_used='lambayı', decided_by='test')
            conn.execute("UPDATE definitions SET text=text || ' im Haus' WHERE sense_id=? AND lang='de'", (sid,))
        self.assertIsNone(native.current(conn, sid, 'de', 'tr'))
        conn.close()
        path = self.tmp / 'stale_fix.jsonl'
        path.write_text(json.dumps(dict(key='Lampe:light_device', field='native_ok_tr', new_value='true')),
                        encoding='utf-8')
        stats = apply_fixes(cfg, path)
        self.assertEqual(stats['applied'], 1, stats)
        conn = db.connect(cfg.path('pipeline_db'))
        old = json.loads(conn.execute("SELECT old_value FROM manual_fixes WHERE field='native_ok_tr'").fetchone()[0])
        self.assertEqual(old['definition'], old_definition)
        self.assertEqual(old['example'], old_example)
        self.assertEqual(old['form_used'], 'lambayı')
        conn.close()


if __name__ == "__main__":
    unittest.main()
