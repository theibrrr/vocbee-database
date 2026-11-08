import importlib.util
from pathlib import Path
import tempfile
import unittest


def module(name):
    path = Path(__file__).resolve().parents[1] / 'tools' / 'review' / f'{name}.py'
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class SensePacketTests(unittest.TestCase):
    def test_whole_words_exact_strata_and_repeatability(self):
        m = module('build_sense_packets')
        entries = {}
        for level in m.LEVELS:
            for i in range(20):
                for j in range(1 if i % 2 else 2):
                    key = f'{level}{i}:{j}'
                    entries[key] = dict(lemma=f'{level}{i}', cefr=level)
        selected, quotas = m.select(entries, 50, 20261108, {'A10'})
        self.assertEqual((selected, quotas), m.select(entries, 50, 20261108, {'A10'}))
        self.assertEqual(len(selected), 50)
        self.assertNotIn('A10:0', selected)
        for k in selected:
            self.assertTrue(all(x in selected for x, e in entries.items() if e['lemma'] == entries[k]['lemma']))
        for level, count in quotas.items():
            self.assertEqual(sum(entries[k]['cefr'] == level for k in selected), count)

    def test_batch_no_word_split_and_refuse_overwrite(self):
        m = module('build_sense_packets')
        entries = {f'{w}:{i}': dict(lemma=w, pos='noun', cefr='A1', target='en', definition='d', example='e', natives={})
                   for w in ['a','b'] for i in range(3)}
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            m.batches(out, entries, 4)
            index = m.read_json(out / 'index.json')
            self.assertEqual([x['senses'] for x in index], [3, 3])
            with self.assertRaises(FileExistsError):
                m.batches(out, entries, 4)

    def test_sense_schema_does_not_change_legacy(self):
        m = module('azure_review')
        old = m.SCHEMA['properties']['fixes']['items']
        new = m.SENSE_SCHEMA['properties']['fixes']['items']
        self.assertNotIn('confidence', old['required'])
        self.assertIn('confidence', new['required'])
        self.assertEqual(new['properties']['confidence']['enum'], ['high','low'])
