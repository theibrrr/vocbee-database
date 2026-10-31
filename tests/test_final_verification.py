import copy
import unittest
from tools.review.azure_review import FINAL_SCHEMA, validate_final_coverage
from wabeely.llm.schema import validate


class FinalVerification(unittest.TestCase):
    def setUp(self):
        self.key = "en:sample:sense"
        self.entries = {self.key: {"lang": "en"}}
        self.answer = {"reviewed": 1, "fixes": [], "checks": [{
            "key": self.key, "target": "ok",
            "natives": [{"lang": l, "status": "ok"} for l in ["tr", "de", "es", "fr"]]}]}

    def test_complete_review_matches_schema_and_coverage(self):
        validate(self.answer, FINAL_SCHEMA)
        validate_final_coverage(self.answer, [self.key], self.entries)

    def test_count_alone_cannot_hide_omitted_or_duplicated_records(self):
        result = copy.deepcopy(self.answer)
        result["checks"] *= 2
        with self.assertRaises(ValueError):
            validate_final_coverage(result, [self.key], self.entries)
        result["checks"] = []
        with self.assertRaises(ValueError):
            validate_final_coverage(result, [self.key], self.entries)

    def test_wrong_language_and_unassigned_fixes_are_rejected(self):
        result = copy.deepcopy(self.answer)
        result["checks"][0]["natives"][0]["lang"] = "en"
        with self.assertRaises(ValueError):
            validate_final_coverage(result, [self.key], self.entries)
        result = copy.deepcopy(self.answer)
        result["fixes"] = [{"key": "another:unassigned:sense"}]
        with self.assertRaises(ValueError):
            validate_final_coverage(result, [self.key], self.entries)
