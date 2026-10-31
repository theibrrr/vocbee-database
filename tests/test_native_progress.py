import json
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from contextlib import closing

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import native_progress as progress


class NativeProgress(unittest.TestCase):
    def test_v8_retry_does_not_stay_at_first_pass_percentage_or_wait_for_sol(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);work=root/'native_work'/'full_v8_test';(work/'batches').mkdir(parents=True)
            for n in range(3):(work/'batches'/f'batch_en_{n}.txt').write_text('batch')
            (work/'run_luna_medium_v8.log').write_text('1. tur: 120 kayıt\ntekrar retry_en_001: 2 sn\nretry_en_002: yanıt okunamadı\n',encoding='utf-16')
            db=root/'calls.db'
            with closing(sqlite3.connect(db)) as conn:
                conn.execute('CREATE TABLE calls(work TEXT,ok INT,batch TEXT,model TEXT,cost_usd REAL,created_at TEXT)')
                conn.executemany('INSERT INTO calls VALUES(?,?,?,?,?,?)',[(str(work),1,'batch_en_1','luna',.01,'2026-01-01'),(str(work),1,'batch_en_2','luna',.01,'2026-01-01'),(str(work),1,'retry_en_1','luna',.01,'2026-01-01')])
                conn.commit()
            with patch.object(progress,'ROOT',root),patch.object(progress,'DB',db):
                result=root/'reports'/'native_full_v8_test';result.mkdir(parents=True)
                (result/'retry_plan.json').write_text(json.dumps(dict(total_batches=4)),encoding='utf-8')
                line=progress.bar(work)
                self.assertIn('Düzeltme',line)
                self.assertIn('% 50.0',line)
                self.assertIn('2/4',line)
                self.assertNotIn('$',line)
                self.assertNotIn('Sol',line)
                (result/'worker_result.json').write_text(json.dumps(dict(status='generation_finished_needs_review',generation_exit_code=0)),encoding='utf-8-sig')
                self.assertIn('%100.0',progress.bar(work))
