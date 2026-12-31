"""Offline tests for dated snapshots, manual intake and comparison."""
from contextlib import closing, redirect_stdout
from io import StringIO
import json
from pathlib import Path
import shutil
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

import archive
import collect
import fp
import scoring


class ArchiveTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        local = self.root/'local'
        paths = patch.multiple(fp, LOCAL=local, DB=local/'test.sqlite3',
                               FIRST=self.root/'records/first', EXTERNAL=self.root/'records/external')
        paths.start()
        self.addCleanup(paths.stop)
        fp.FIRST.mkdir(parents=True)

    def batch(self, name='a', model='demo', day=1, version='1', ids=None, invalid=False):
        ids = ids or scoring.SPEC['ids']
        header = dict(id=name, bank='1.1', model=model, provider='demo', client='manual',
                      version=version, effort='unknown', settings='test', note='core-v1',
                      variant='A', repeats=3, ids=ids, languages=['zh-Hans','en'], format='first-answer-v1')
        rows = list(collect.plan(ids, header['languages'], 'A', 3, name))
        for i, row in enumerate(rows):
            text = 'Cat' if day == 1 else ('Dog' if row['round'] == 3 else 'ＣＡＴ')
            row.update(at=f'2026-02-{day:02}T02:00:00+08:00', raw=text+'.',
                       first=text, concept='ignored', status='single')
            if invalid and i == 0:
                row.update(raw='No answer', first='', concept='', status='invalid')
        path = fp.FIRST/(name+'.jsonl')
        path.write_text(''.join(json.dumps(r)+'\n' for r in [header, *rows]), encoding='utf-8')
        return path

    def seal(self, *runs, suffix=''):
        with closing(sqlite3.connect(':memory:')) as db:
            archive.load(db)
            return archive.seal(db, list(runs), suffix)

    def test_same_label_on_new_date_does_not_replace_first(self):
        self.batch()
        self.batch('b', day=2, version='2')
        path = self.seal('a')
        before = path.read_bytes()
        self.assertEqual(path.stem, '2026-01-31')
        self.assertEqual(self.seal('b').stem, '2026-02-01')
        self.assertEqual(before, path.read_bytes())
        self.assertEqual(fp.build()['snapshots'], 2)
        with closing(sqlite3.connect(':memory:')) as db:
            archive.load(db)
            result = archive.compare(db, 'a', 'b')
            self.assertAlmostEqual(result['mean'], 2/3)
            self.assertEqual(result['changed_conditions'], ['version'])
            self.assertEqual(len(result['overlap']), 16)
            self.assertIn('2026-02-01', archive.markdown(db))
            with self.assertRaises(ValueError):
                archive.compare(db, 'a', 'a')

    def test_refuse_duplicates_and_overwrite(self):
        self.batch()
        self.batch('b')
        for ids in [(), ('a','a'), ('a','b'), ('a','missing')]:
            with self.assertRaises(ValueError):
                self.seal(*ids)
        path = self.seal('a')
        before = path.read_bytes()
        for run, suffix in [('a','next'), ('b',''), ('b','../evil')]:
            with self.assertRaises(ValueError):
                self.seal(run, suffix=suffix)
        self.seal('b', suffix='later')
        self.assertEqual(path.read_bytes(), before)
        self.assertEqual(fp.build(check=True)['snapshot_runs'], 2)

    def test_invalid_kept_but_no_partial_score(self):
        self.batch()
        self.batch('b', model='another', invalid=True)
        self.seal('a','b')
        with closing(sqlite3.connect(':memory:')) as db:
            archive.load(db)
            result = archive.compare(db,'a','b')
            self.assertIsNone(result['mean'])
            self.assertEqual(sum(v is None for v in result['overlap'].values()), 1)
            self.assertIn('47/48', archive.markdown(db))

    def test_only_exact_core_and_actual_text(self):
        self.batch(ids=['N01'])
        with self.assertRaisesRegex(ValueError, '固定核心'):
            self.seal('a')
        p = self.batch()
        head,*rows = fp.objects(p)
        for row in rows:
            row.update(first='',raw='',status='error',concept='')
        p.write_text(''.join(json.dumps(r)+'\n' for r in [head,*rows]),encoding='utf-8')
        with self.assertRaisesRegex(ValueError, '原文'):
            self.seal('a')

    def test_integrity_check_covers_each_answer_and_protocol(self):
        path = self.batch()
        stamp = self.seal('a')
        fp.build()
        before = fp.DB.read_bytes()
        orig = path.read_bytes()
        path.write_bytes(orig.replace(b'Cat.', b'Cat!', 1))
        with self.assertRaisesRegex(ValueError,'快照'):
            fp.build()
        self.assertEqual(fp.DB.read_bytes(), before)
        path.write_bytes(orig)
        with patch.dict(scoring.SPEC, score='a new scoring method'):
            with self.assertRaisesRegex(ValueError,'快照'):
                fp.build(check=True)
        saved = json.loads(stamp.read_text(encoding='utf-8'))
        saved['extra'] = 'unexpected metadata'
        stamp.write_text(json.dumps(saved),encoding='utf-8')
        with self.assertRaisesRegex(ValueError,'快照'):
            fp.build(check=True)

    def test_agy_chooses_one_profile_and_separates_routes(self):
        options = ['gemini-test-high', 'gemini-test-low', 'gemini-pro-orchestrator',
                   'other-test-medium', 'named', 'auto']
        self.assertEqual(archive.agy_choices(options),
                         (['gemini-test-low','other-test-medium','named'],
                          ['gemini-pro-orchestrator','auto']))

    def test_manual_48_answers_can_be_reviewed_added_and_archived(self):
        args = ['collect.py','--manual','--core','--model','private-test','--provider','demo',
                '--source','offline','--client-version','1','--note','temperature unknown']
        shutil.copytree(fp.ROOT/'bank', self.root/'bank')
        with patch.object(collect,'ROOT',self.root), \
                patch('sys.argv',args), redirect_stdout(StringIO()), \
                patch('subprocess.run') as call, patch('builtins.input',side_effect=['Cat','/end']*48):
            (self.root/'bench').mkdir()
            (self.root/'bench/core-v1.json').write_text(json.dumps(scoring.SPEC),encoding='utf-8')
            collect.main()
            call.assert_not_called()
        with redirect_stdout(StringIO()), patch('builtins.input',return_value=''):
            file = fp.review(next(fp.LOCAL.glob('*.jsonl')))
        h,*rows = fp.objects(file)
        self.assertEqual((h['client'],h['bank'],h['note'],len(rows)), ('offline','1.1','core-v1',48))
        self.assertIn('manual',h['settings'])
        fp.build(file)
        self.seal(h['id'])
        self.assertEqual(fp.build()['snapshot_runs'], 1)


class PublishedArchive(unittest.TestCase):
    def test_original_pilot_and_archive_stay_separate(self):
        with closing(sqlite3.connect(':memory:')) as db:
            archive.load(db)
            pilot = '20261231T144716Z-4d403687'
            current = '20261231T150913Z-a97eb82d-01'
            ids = dict(db.execute("SELECT run_id,snapshot FROM timeline"))
            self.assertEqual(ids[pilot], '2026-12-31-pilot')
            self.assertEqual(ids[current], '2026-12-31')
            self.assertNotIn(pilot, json.loads(scoring.ROSTER.read_text(encoding='utf-8')))
            result = archive.compare(db, pilot, current)
            self.assertAlmostEqual(result['mean'], 35/48)
            self.assertEqual(result['changed_conditions'], [])
            self.assertAlmostEqual(result['overlap']['N01/zh-Hans'], 1/3)
            self.assertEqual(result['overlap']['G01/zh-Hans'], 1)
            group = list(db.execute("SELECT * FROM timeline WHERE snapshot='2026-12-31'"))
            self.assertEqual(len({r['model'] for r in group}), 16)
            self.assertEqual([sum(r[k] for r in group) for k in
                              ('attempts','valid','invalid','errors')], [768,759,7,2])
            self.assertEqual(sum(r['valid']==48 for r in group), 14)

    def test_published_markdown_rebuilds(self):
        with closing(sqlite3.connect(':memory:')) as db:
            archive.load(db)
            self.assertEqual(archive.markdown(db), archive.REPORT.read_text(encoding='utf-8'))
            for r in db.execute('SELECT * FROM timeline'):
                self.assertEqual(r['attempts'], 48)
                self.assertEqual(r['valid']+r['invalid']+r['errors'], 48)
            self.assertEqual(db.execute('PRAGMA foreign_key_check').fetchall(), [])


if __name__ == '__main__':
    unittest.main()
