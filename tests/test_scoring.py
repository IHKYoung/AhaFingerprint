"""Synthetic panels keep the holdout and ranking checks independent of real outputs."""
from collections import Counter
from fractions import Fraction
import json
import subprocess
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

import collect
import agy_panel
import compare
import fp
import scoring as sc


class ScoringTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.questions = collect.questions()

    def run_file(self, name, answers, *, label=None, effort='max', invalid=False):
        path = self.folder / (name+'.jsonl')
        records = [dict(format='first-answer-v1', id=name, bank=sc.SPEC['bank'],
                        model=label or name, provider='test', client='demo', version='v1',
                        effort=effort, settings='synthetic', ids=sc.SPEC['ids'], variant='A',
                        languages=sc.SPEC['languages'], repeats=len(answers), note='core-v1')]
        for i, word in enumerate(answers, 1):
            for qid, lang in sc.CELLS:
                skip = invalid and (qid, lang) == sc.CELLS[0] and i==1
                records.append(dict(qid=qid, lang=lang, round=i, at='2026-12-01T00:00:00Z',
                    prompt=self.questions[qid,'A',lang][0], raw=word,
                    status='invalid' if skip else 'single', first='' if skip else word,
                    concept='' if skip else 'ignored by matching'))
        path.write_text(''.join(json.dumps(r, ensure_ascii=False)+'\n' for r in records),encoding='utf-8')
        return path

    def populate(self, files):
        db = sqlite3.connect(':memory:')
        self.addCleanup(db.close)
        fp.populate(db, files, [])
        return db

    def test_intersection_and_normalization(self):
        self.assertEqual(sc.normalize('  ＢlUe   Whale。  '), 'blue whale')
        self.assertEqual(sc.normalize(' ４２！'), '42')
        self.assertNotEqual(sc.normalize('蓝色'), sc.normalize('Blue'))
        self.assertEqual(sc.intersection(Counter(['A','B']),Counter(['A'])), Fraction(1,2))
        self.assertEqual(sc.intersection(Counter(['A','A','B']),Counter(['A','C'])), Fraction(1,2))
        self.assertEqual(sc.overlap({'a': Counter('AB'), 'b': Counter('CC')},
                                    {'a': Counter('A'), 'b': Counter('C')}), Fraction(3,4))
        with self.assertRaises(ValueError):
            sc.overlap({'a':Counter('A')}, {'b':Counter('B')})

    def test_label_is_only_used_after_matching(self):
        db=self.populate([self.run_file('a', ['X','X','Y']), self.run_file('b', ['Y','Y','X'])])
        data=sc.evaluate(db, ['a','b'])
        self.assertEqual(data['matrix'], [[1,0],[0,1]])
        self.assertEqual(data['queries'][0]['winners'], ['b'])
        self.assertEqual(data['queries'][1]['winners'], ['a'])
        self.assertEqual(data['summary']['miss'], 2)
        self.assertEqual(data['cells'][0]['cross'], 0)
        self.assertEqual(data['cells'][0]['repeats'], 2)
        self.assertEqual(len(data['samples']),32)
        self.assertIn('0/2 唯一命中',compare.markdown(data))

    def test_tie_and_no_match_not_treated_as_wins(self):
        db=self.populate([self.run_file('a', ['A','B','A']), self.run_file('b', ['B','A','C'])])
        data=sc.evaluate(db, ['b','a'])
        self.assertEqual(data['summary'],dict(tie=1,none=1,hit=0,miss=0))
        self.assertEqual(data['queries'][1]['winners'], ['a','b'])
        self.assertEqual(data['queries'][0]['winners'], [])
        self.assertEqual(data['cells'][0]['cross'], 0.5)

    def test_invalid_batch_is_reported(self):
        db=self.populate([self.run_file('a', ['X']*3), self.run_file('b', ['Y']*3),
                          self.run_file('c', ['Y']*3, invalid=True)])
        d=sc.evaluate(db, ['a','b','c'])
        self.assertEqual(d['excluded'][0]['name'],'c')
        self.assertEqual(d['models'], ['a','b'])
        self.assertEqual(d['summary']['hit'],2)

    def test_mixed_settings_or_duplicate_labels_rejected(self):
        db=self.populate([self.run_file('a',['x']*3),self.run_file('b',['y']*3,effort='low'),
                          self.run_file('c',['z']*3,label='a')])
        for other in ['b','c','a','missing']:
            with self.assertRaises(ValueError):
                sc.evaluate(db, ['a',other])

    def test_new_query_without_promoting_or_reusing_batch(self):
        a=self.run_file('a', ['Blue']*3)
        db=self.populate([a, self.run_file('b', ['Red']*3)])
        roster=self.folder/'ids.json'
        roster.write_text('["a","b"]',encoding='utf-8')
        with patch.object(compare,'ROSTER',roster):
            path=self.run_file('new', ['blue!'], label='b')
            self.assertEqual(compare.rank_query(db,path)['winners'],['a'])
            self.assertEqual(db.execute('SELECT count(*) FROM runs').fetchone()[0],2)
            with self.assertRaises(ValueError):
                compare.rank_query(db,a)

    def test_same_everywhere_has_zero_utility(self):
        refs = {name: {'all':Counter('XX'), 'good':Counter([name,name]), 'noise':Counter('XY')}
                for name in ['A','B','C']}
        keyed = {n:{(q,'en'):v for q,v in data.items()} for n,data in refs.items()}
        ranked = sc.rank_cells(keyed)
        self.assertEqual([(r['qid'],r['utility']) for r in ranked],
                         [('good',1.0),('all',0.0),('noise',-0.5)])

    def test_cell_selection_never_uses_test_words(self):
        keys = sc.CELLS+sc.EXTRA_CELLS
        refs = {n:{key: Counter([n,n] if i<8 else ['x','x']) for i,key in enumerate(keys)}
                for n in ['a','b']}
        query = {n:{key: Counter([n] if i<8 else ['x']) for i,key in enumerate(keys)}
                 for n in refs}
        result = sc.selection_test(refs,query)
        changed = sc.selection_test(refs,dict(a=query['b'],b=query['a']))
        self.assertEqual(result['cells'],changed['cells'])
        self.assertEqual([c['group'] for c in result['comparisons']],sc.EXTRA['comparisons'])
        self.assertEqual(result['comparisons'][2]['hit'],2)
        self.assertEqual(changed['comparisons'][2]['miss'],2)
        self.assertEqual(result['comparisons'][3]['tie'],2)

    def test_agy_export_only_one_successful_response(self):
        job = next(collect.plan(['P02'], ['en'], 'A', 1, 'demo'))
        for turns in (1,2):
            payload = dict(response='Nice.\\n', status='SUCCESS', conversation_id='hidden',num_turns=turns)
            proc = subprocess.CompletedProcess([], 0, stdout=json.dumps(payload))
            with patch('subprocess.run',return_value=proc):
                item = agy_panel.sample('agy','example',job)
            self.assertEqual(item['status'],'pending' if turns==1 else 'invalid')
            self.assertNotIn('hidden',json.dumps(item))

    def test_full_extension_and_portable_quiz(self):
        files = []
        extras = []
        for label in ['a','b','c']:
            core = self.run_file(label,[label]*3)
            files.append(core)
            for i, block in enumerate(sc.EXTRA['blocks']):
                batch_id = f'{label}-extra-{i}'
                extras.append(batch_id)
                path = self.folder/(batch_id+'.jsonl')
                head = next(fp.objects(core))
                head.update(id=batch_id, bank='1.2', note='selection-v1', **block)
                rows = [head]
                for job in collect.plan(head['ids'],head['languages'],'A',3,123):
                    rows.append(dict(job, at='2026-12-01T00:00:00Z',status='single',
                                     raw='same',first='same',concept=''))
                path.write_text(''.join(json.dumps(x)+'\n' for x in rows),encoding='utf-8')
                files.append(path)
        db = self.populate(files)
        result = sc.evaluate(db, ['a','b','c'])
        result['selection'] = sc.extended(db, ['a','b','c'], extras)
        self.assertEqual(result['selection']['comparisons'][-1]['tie'],3)
        page = compare.render_quiz(result)
        data = json.loads(page.split('id="source">')[1].split('</script>')[0])
        self.assertEqual(len(data['quiz']),8)
        self.assertEqual(len(data['cells']),20)
        self.assertEqual(len(data['groups']),5)
        self.assertNotIn('__QUIZ__',page)
        self.assertNotIn('ignored by matching',page)
        self.assertIn('新增 4 格',compare.markdown(result))


if __name__ == '__main__':
    unittest.main()
