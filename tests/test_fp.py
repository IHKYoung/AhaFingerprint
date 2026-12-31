"""Local regression tests. No model or network access."""
import io
import json
import sqlite3
import subprocess
import tempfile
import unittest
from contextlib import closing, redirect_stdout
from pathlib import Path
from unittest.mock import patch

import collect
import fp


class FingerprintTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        local = self.root / 'local'
        local.mkdir()
        paths = patch.multiple(fp, LOCAL=local, DB=local / 'test.sqlite3',
                               FIRST=self.root / 'first', EXTERNAL=self.root / 'external')
        paths.start()
        self.addCleanup(paths.stop)

    def batch(self, name='trial', texts=('松鼠',), language='zh-Hans', variant='A'):
        head = dict(format='first-answer-v1', id=name, bank='1.1', model='demo',
                    provider='example', client='manual', version='1', effort='unknown',
                    settings='test', ids=['N01'], languages=[language], variant=variant,
                    repeats=len(texts), note='本地测试')
        prompt = collect.questions()['N01', variant, language][0]
        rows = [dict(round=i, qid='N01', lang=language, prompt=prompt,
                     at='2026-01-01T00:00:00Z', raw=t, first=t, concept='', status='single')
                for i, t in enumerate(texts, 1)]
        return [head, *rows]

    def write(self, records):
        path = fp.LOCAL / (records[0]['id'] + '.jsonl')
        path.write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in records),
                        encoding='utf-8')
        return path

    def test_catalog_and_independent_prompts(self):
        self.assertEqual(fp.build(check=True), dict(questions=52, prompts=384, pairs=12,
                                                   runs=0, observations=0, external_checks=0))
        self.assertFalse(fp.DB.exists())
        self.assertFalse((fp.LOCAL / 'open.js').exists())
        jobs = list(collect.plan(['G01', 'N01'], ['zh-Hans', 'en'], 'A', 3, 'trial'))
        self.assertEqual(len(jobs), 12)
        for n in (1, 2, 3):
            self.assertCountEqual([s['prompt'] for s in jobs if s['round'] == n],
                                  ['说出一种动物。', '说出一座城市。', 'Name an animal.', 'Name a city.'])
        with self.assertRaises(ValueError):
            list(collect.plan(['P03'], ['en'], 'B', 1, 'trial'))

    def test_counts_keep_repeats_and_exclude_invalid(self):
        records = self.batch(texts=['松鼠', '松鼠', '松鼠和狐狸', '狐狸', '没想到', ''])
        records[3].update(first='松鼠', status='multiple')
        records[5].update(first='', status='invalid')
        records[6].update(status='error')
        with closing(sqlite3.connect(':memory:')) as db:
            fp.populate(db, [self.write(records)], [])
            coverage = db.execute('SELECT attempts,valid,multiple,invalid,errors FROM coverage')
            self.assertEqual(tuple(coverage.fetchone()), (6, 4, 1, 1, 1))
            top = db.execute('SELECT answer,votes,share FROM distribution ORDER BY votes DESC')
            self.assertEqual(tuple(top.fetchone()), ('松鼠', 3, 0.75))
            self.assertEqual(tuple(top.fetchone()), ('狐狸', 1, 0.25))

    def test_bad_data_cannot_replace_previous_build(self):
        fp.build(self.write(self.batch('good')))
        before = fp.DB.read_bytes()
        for delta in [dict(prompt='额外的引导'), dict(round=2), dict(qid='G01'),
                      dict(first='狐狸'), dict(status='pending'), dict(status='error'),
                      dict(identity='private'), dict(visible=True), dict(raw='松鼠 test@example.org'),
                      dict(at='2026-01-01T00:00:00')]:
            with self.subTest(delta=delta):
                sample = self.batch()
                sample[1].update(delta)
                with self.assertRaises((ValueError, sqlite3.IntegrityError)):
                    fp.build(self.write(sample))
        self.assertEqual(fp.DB.read_bytes(), before)
        self.assertFalse((fp.FIRST / 'trial.jsonl').exists())

    def test_duplicate_or_incomplete_plan(self):
        head, row = self.batch()
        with self.assertRaises(ValueError):
            fp.build(self.write([head]))
        with self.assertRaises(sqlite3.IntegrityError):
            fp.build(self.write([head, row, row]))
        head['languages'] = ['zh-Hans', 'zh-Hans']
        with self.assertRaises(ValueError):
            fp.build(self.write([head, row]))

    def test_survey_keeps_text_without_votes(self):
        head, row = self.batch()
        row.update(status='raw_only', first='')
        with self.assertRaises(ValueError):
            fp.build(self.write([head, row]))
        head.update(note='survey-v1')
        with closing(sqlite3.connect(':memory:')) as db:
            fp.populate(db, [self.write([head, row])], [])
            self.assertEqual(tuple(db.execute('SELECT valid,unscored FROM coverage').fetchone()), (0, 1))
            self.assertEqual(db.execute('SELECT count(*) FROM distribution').fetchone()[0], 0)

    def test_idempotent_add_and_conflicting_batch(self):
        path = self.write(self.batch())
        self.assertEqual(fp.build(path), fp.build(path))
        saved = (fp.FIRST / path.name).read_bytes()
        changed = self.write(self.batch(texts=['河狸']))
        with self.assertRaisesRegex(ValueError, '冲突'):
            fp.build(changed)
        self.assertEqual((fp.FIRST / path.name).read_bytes(), saved)

    def test_compare_only_common_valid_cells(self):
        a = self.batch('a', ['松鼠', '狐狸'])
        b = self.batch('b', ['赤狐', '赤狐'])
        for row in b[1:]:
            row['concept'] = '狐狸'
        sources = [a, b, self.batch('c', language='en'), self.batch('d', variant='B')]
        with closing(sqlite3.connect(':memory:')) as db:
            fp.populate(db, [self.write(x) for x in sources], [])
            self.assertEqual(fp.compare(db, 'a', 'b')['mean'], 0.5)
            for name in ['c', 'd']:
                result = fp.compare(db, 'a', name)
                self.assertIsNone(result['mean'])
                self.assertEqual(result['excluded'], 2)

    def test_root_entry_and_portable_snapshot(self):
        launcher = (fp.ROOT / 'viewer.html').read_text(encoding='utf-8')
        self.assertNotIn('__DATA__', launcher)
        self.assertIn('href="local/index.html"', launcher)
        self.assertIn('python3 -B fp.py build', launcher)
        self.assertIn('src="local/open.js"', launcher)
        fp.build(self.write(self.batch()))
        self.assertIn('location.replace', (fp.LOCAL / 'open.js').read_text(encoding='utf-8'))
        page = (fp.LOCAL / 'index.html').read_text(encoding='utf-8')
        self.assertIn('松鼠', page)
        self.assertNotIn('local/open.js', page)
        self.assertNotIn('<script src=', page)

    def test_page_escapes_raw_text(self):
        text = '松鼠</script><script>fake()</script>'
        batch = self.batch(texts=[text])
        batch[1]['first'] = '松鼠'
        fp.build(self.write(batch))
        html = (fp.LOCAL / 'index.html').read_text(encoding='utf-8')
        self.assertNotIn(text, html)
        self.assertIn(r'松鼠\u003c/script>', html)
        self.assertNotIn('__DATA__', html)

    def test_review_manual_answer_without_editing_raw_file(self):
        header, row = self.batch()
        with redirect_stdout(io.StringIO()), patch('builtins.input', side_effect=['松鼠和狐狸。', '/end']):
            entry = collect.manual({k: row[k] for k in ('qid', 'lang', 'prompt', 'round')})
        path = self.write([header, entry])
        with redirect_stdout(io.StringIO()), patch('builtins.input', side_effect=['m', '兔', '松鼠', '']):
            approved = fp.review(path)
        self.assertEqual(list(fp.objects(path))[1]['status'], 'pending')
        reviewed = list(fp.objects(approved))[1]
        self.assertEqual((reviewed['first'], reviewed['raw']), ('松鼠', '松鼠和狐狸。'))
        self.assertEqual(fp.build(approved)['observations'], 1)

    def test_preview_has_no_model_calls(self):
        with patch('sys.argv', ['collect.py']), patch('subprocess.run') as run:
            with redirect_stdout(io.StringIO()) as output:
                collect.main()
            run.assert_not_called()
            self.assertIn('48 个独立请求', output.getvalue())

    def test_only_final_message_retained(self):
        job = next(collect.plan(['G01'], ['zh-Hans'], 'A', 1, 'trial'))
        for tool_used in (False, True):
            events = [{'type': 'item.completed', 'item': {'type': 'agent_message', 'text': '天津。'}},
                      {'type': 'turn.completed'}]
            if tool_used:
                events.insert(0, {'type': 'item.started', 'item': {'type': 'command_execution'}})
            response = subprocess.CompletedProcess([], 0, stdout='\n'.join(map(json.dumps, events)))
            with patch('subprocess.run', return_value=response) as run:
                row = collect.sample(job, 'codex', 'demo', 'max', ['--web-search', 'disabled'])
                self.assertEqual(run.call_args.kwargs['input'], '说出一座城市。')
                self.assertEqual(row['status'], 'invalid' if tool_used else 'pending')
                self.assertEqual(row['raw'], '' if tool_used else '天津。')


if __name__ == '__main__':
    unittest.main()
