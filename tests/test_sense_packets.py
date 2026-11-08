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
            import hashlib
            for b in index:
                self.assertEqual(hashlib.sha256((out/'batches'/(b['batch']+'.txt')).read_bytes()).hexdigest(),b['sha256'])
            with self.assertRaises(FileExistsError):
                m.batches(out, entries, 4)

    def test_sense_schema_does_not_change_legacy(self):
        m = module('azure_review')
        old = m.SCHEMA['properties']['fixes']['items']
        new = m.SENSE_SCHEMA['properties']['fixes']['items']
        self.assertNotIn('confidence', old['required'])
        self.assertIn('confidence', new['required'])
        self.assertEqual(new['properties']['confidence']['enum'], ['high','low'])

    def test_verify_sends_only_flagged_words(self):
        m = module('azure_review')
        batch = 'TARGET: de\n\n## WORD: a\n[a:x] noun\n  t\n[a:y] noun\n\n## WORD: b\n[b:z] verb\n  u\n'
        out = m.flagged_blocks(batch, {'a:y'})
        self.assertTrue(out.startswith('TARGET: de\n'))
        self.assertIn('[a:x]', out)
        self.assertIn('[a:y]', out)
        self.assertNotIn('[b:z]', out)
        self.assertIn('note_decisions', m.SENSE_SCHEMA_NOTES['required'])
        self.assertIn('confidence', m.SENSE_SCHEMA_NOTES['properties']['fixes']['items']['required'])
        self.assertNotIn('note_decisions', m.SENSE_SCHEMA['required'])

    def test_sense_checklist_gaps(self):
        m = module('azure_review')
        nat = lambda langs: [dict(lang=l, status='ok') for l in langs]
        checks = [dict(key='a:x', target='ok', natives=nat(['en', 'tr', 'es', 'fr'])),
                  dict(key='b:y', target='ok', natives=nat(['en', 'tr', 'es']))]
        self.assertEqual(m.sense_check_gaps(checks, ['a:x', 'b:y', 'c:z'], 'de'), ['b:y', 'c:z'])
        self.assertIn('checks', m.SENSE_CHECKS_SCHEMA['required'])
        self.assertNotIn('checks', m.SENSE_SCHEMA['required'])

    def test_collector_requires_all_source_dependencies(self):
        m = module('collect_sense_review')
        rows = [dict(field='definition'), dict(field='native_ok_tr')]
        self.assertEqual(len(m.dependencies(rows, 'en')), 3)
        rows += [dict(field='native_ok_'+n) for n in ['de','es','fr']]
        self.assertEqual(m.dependencies(rows,'en'), [])
        self.assertTrue(m.dependencies([dict(field='translation_tr')],'en'))
        self.assertTrue(m.dependencies([dict(field='example_tr')],'en'))

    def test_collector_rejects_conflicting_or_unsafe_fields(self):
        m=module('collect_sense_review')
        import json
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'fixes.jsonl'
            row=dict(key='x:y',target='en',field='drop_sense',old_value='',new_value='',
                     alternatives=[],form_used='',severity='error',confidence='high',reason='x',source='test')
            path.write_text(json.dumps(row),encoding='utf-8')
            with self.assertRaises(ValueError):m.load_findings(path)
            row['field']='translation_tr'
            other=dict(row,new_value='a')
            path.write_text(json.dumps(row)+'\n'+json.dumps(other),encoding='utf-8')
            with self.assertRaises(ValueError):m.load_findings(path)
