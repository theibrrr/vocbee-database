import copy
import json
import unittest
from wabeely import db
from wabeely.config import load_config
from tools.import_manual_senses import import_batch


class ManualSenses(unittest.TestCase):
    def setUp(self):
        self.conn = db.connect(":memory:")
        db.init_schema(self.conn)
        self.cfg = load_config(target="en")
        self.conn.execute("INSERT INTO words(lang,lemma,pos_list,game_length_ok,created_at) "
                          "VALUES ('en','bank','[]',1,'now')")
        self.conn.commit()
        self.row = dict(lemma="bank", pos="noun", cefr="A2", gloss="the land beside a river",
                        definition="the land along the edge of a river",
                        example="We sat on the bank beside the river.", form_used="bank",
                        translations={"tr": ["kıyı"], "de": ["Ufer"], "es": ["orilla"], "fr": ["rive"]})
        self.allowed = {("bank", "noun", "A2", self.row["gloss"])}

    def tearDown(self):
        self.conn.close()

    def test_complete_atomic_import_is_idempotent(self):
        first = import_batch(self.cfg, self.conn, [self.row], self.allowed, apply=True)
        self.assertEqual(len(first["created"]), 1)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM translations").fetchone()[0], 4)
        self.assertEqual(self.conn.execute("SELECT status FROM stage_status").fetchone()[0], "done")
        again = import_batch(self.cfg, self.conn, [self.row], self.allowed, apply=True)
        self.assertEqual(again["skipped"], 1)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM senses").fetchone()[0], 1)

    def test_incomplete_translations_cannot_create_partial_sense(self):
        row = copy.deepcopy(self.row)
        del row["translations"]["fr"]
        with self.assertRaises(ValueError):
            import_batch(self.cfg, self.conn, [row], self.allowed, apply=True)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM senses").fetchone()[0], 0)

    def test_batch_validation_precedes_any_writes(self):
        other = copy.deepcopy(self.row)
        other["gloss"] = "another river edge"
        other["example"] = "Missing answer entirely."
        with self.assertRaises(ValueError):
            import_batch(self.cfg, self.conn, [self.row, other],
                         self.allowed | {("bank", "noun", "A2", other["gloss"])}, apply=True)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM senses").fetchone()[0], 0)

    def test_gender_is_stored_in_pipeline_grammar_column(self):
        cfg = load_config(target="fr")
        self.conn.execute("INSERT INTO words(lang,lemma,pos_list,game_length_ok,created_at) "
                          "VALUES ('fr','lampe','[]',1,'now')")
        self.conn.commit()
        row = dict(lemma="lampe", pos="noun", cefr="A1", gloss="a device for giving light",
                   gender="f", definition="objet qui produit de la lumière pour éclairer une pièce",
                   example="Une lampe éclaire le bureau pendant la nuit.", form_used="lampe",
                   translations={"en": ["lamp"], "tr": ["lamba"], "de": ["Lampe"], "es": ["lámpara"]})
        result = import_batch(cfg, self.conn, [row],
                              {("lampe", "noun", "A1", row["gloss"])}, apply=True)
        sid = result["created"][0]["sense_id"]
        self.assertEqual(json.loads(self.conn.execute(
            "SELECT grammar FROM senses WHERE sense_id=?", (sid,)).fetchone()[0]), {"gender": "f"})

    def test_restore_preserves_the_proven_old_sense_key(self):
        self.conn.execute("INSERT INTO manual_fixes(source,fix_key,field,new_value,status,applied_at) "
                          "VALUES ('prior','bank:river_bank','drop_sense','{}','applied','now')")
        self.conn.commit()
        row = dict(self.row, restore_sense_key="river_bank")
        result = import_batch(self.cfg, self.conn, [row], self.allowed, apply=True)
        self.assertEqual(result["created"][0]["key"], "bank:river_bank")
        again = import_batch(self.cfg, self.conn, [row], self.allowed, apply=True)
        self.assertEqual(again["skipped"], 1)

    def test_unproven_restore_cannot_claim_an_identity(self):
        row = dict(self.row, restore_sense_key="unrelated_identity")
        with self.assertRaises(ValueError):
            import_batch(self.cfg, self.conn, [row], self.allowed, apply=True)
        self.assertEqual(self.conn.execute("SELECT COUNT(*) FROM senses").fetchone()[0], 0)
