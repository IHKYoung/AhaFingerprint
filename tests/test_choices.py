"""Behavioral pilot tests. Offline, including label joins and tie handling."""
from contextlib import redirect_stdout
import importlib.util
from io import StringIO
from itertools import product
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import fp


def module(name):
    path = fp.ROOT/'experiments/choices-v1'/(name+'.py')
    spec = importlib.util.spec_from_file_location('pilot_'+name, path)
    instance = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(instance)
    return instance


pilot = module('score')


class ChoiceTests(unittest.TestCase):
    def test_preview_offline(self):
        sample = module('sample')
        with patch('sys.argv',['sample.py']),patch('subprocess.run') as invoke, \
                redirect_stdout(StringIO()) as output:
            sample.main()
        self.assertIn('144 requests',output.getvalue())
        invoke.assert_not_called()

    def test_shape_ignores_transport_whitespace_and_metadata(self):
        item = dict(qid='B2',raw='  **lastLogin**\n',choice='lastLogin',status='ok',model='ignored')
        self.assertEqual(pilot.signals(item), ('lastLogin',(False,True,False)))
        item.update(model='changed',raw='\n**lastLogin**  ')
        self.assertEqual(pilot.signals(item), ('lastLogin',(False,True,False)))
        item.update(qid='A2',choice='Otter',raw='Otter.\n')
        self.assertEqual(pilot.signals(item), ('otter',(False,False,False)))
        item.update(status='missing')
        self.assertIsNone(pilot.signals(item))

    def test_ties_do_not_break_by_label_and_zero_abstains(self):
        keys = ['A1','A2']
        signals = {k:('same',(0,0,0)) for k in product(pilot.MODELS,pilot.ROUNDS,keys)}
        self.assertEqual(pilot.agreement(signals,'A1'),(1,1))
        self.assertEqual(pilot.summary(pilot.evaluate(signals, keys)), '0 / 4 / 0 / 0')
        for m,n,q in signals:
            signals[m,n,q] = (str(n),(0,0,0))
        self.assertEqual(pilot.summary(pilot.evaluate(signals, keys)), '0 / 0 / 0 / 4')
        for m,n,q in signals:
            signals[m,n,q] = (m,(0,0,0))
        self.assertEqual(pilot.agreement(signals,'A1'),(1,0))
        self.assertEqual(pilot.summary(pilot.evaluate(signals, keys)), '4 / 0 / 0 / 0')
        self.assertEqual(pilot.summary(pilot.evaluate(signals,keys,measure='style')),'0 / 4 / 0 / 0')

    def test_held_out_query_is_separate_from_ref_and_content_from_style(self):
        signals = {(m,n,'B2'):(m if n!=2 else 'another', ('one',))
                   for m,n in product(pilot.MODELS,pilot.ROUNDS)}
        first = pilot.MODELS[0]
        self.assertEqual(pilot.evaluate(signals,['B2'],3)[0][2][first], 0.5)
        self.assertEqual(pilot.evaluate(signals,['B2'],3,'both')[0][2][first], 0.75)
        self.assertEqual(pilot.evaluate(signals,['B2'],2)[0][1], 'none')

    def test_records_roundtrip_and_public_report(self):
        rows = list(fp.objects(pilot.DATA))
        self.assertEqual(pilot.markdown(rows), pilot.REPORT.read_text(encoding='utf-8'))
        self.assertEqual(pilot.render(rows), pilot.PAGE.read_text(encoding='utf-8'))
        dangerous = [rows[0],dict(rows[1],raw=rows[1]['raw']+'</script><script>bad()</script>'),*rows[2:]]
        self.assertNotIn('</script><script>bad()',pilot.render(dangerous))
        _,tokens,groups = pilot.panels(rows)
        for group,expected in [('旧题',[1,1,0]),('新题',[2,3,3]),('合并',[2,3,1])]:
            hits = [sum(row[1]=='hit' for row in pilot.evaluate(tokens,groups[group],n))
                    for n in pilot.ROUNDS]
            self.assertEqual(hits,expected)
        header,*samples = rows
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            source, labels = [header],[]
            for i,row in enumerate(samples):
                src = dict(row,key=str(i))
                choice = src.pop('choice')
                if src['status'] in ('ok','missing'):
                    src['status']='pending'
                source.append(src)
                labels.append(dict(key=str(i),qid=row['qid'],raw=row['raw'],choice=choice or '__missing__'))
            def write(name, entries):
                (folder/name).write_text(''.join(json.dumps(x)+'\n' for x in entries), encoding='utf-8')
            write('source.jsonl',source)
            write('labeled.jsonl',labels[::-1])
            self.assertEqual(list(fp.objects(pilot.assemble(folder))),rows)
            labels[0]['raw']+='edited'
            write('labeled.jsonl',labels)
            with self.assertRaises(ValueError):
                pilot.assemble(folder)

    def test_follow_up_is_separate_and_complete(self):
        records = list(fp.objects(pilot.TRANSFER))
        answers = pilot.follow_up(records)
        self.assertEqual(len(answers),4)
        self.assertEqual(answers['Carbon']['C08-base'],['ask','draft','ask'])
        self.assertEqual(sum(v.count('ask') for group in answers.values() for v in group.values()),2)
        for labels in answers.values():
            self.assertEqual(set(labels),{'C08-base','C08-variant'})
            self.assertTrue(all(len(v)==3 for v in labels.values()))
        with self.assertRaises(ValueError):
            pilot.validate(records)
        with self.assertRaises(ValueError):
            pilot.follow_up(records[:-1])

    def test_missing_decision_excludes_question_for_everyone(self):
        rows = list(fp.objects(pilot.DATA))
        bad = [rows[0],dict(rows[1],status='missing',choice=''),*rows[2:]]
        self.assertIn('不计分的题面为',pilot.markdown(bad))
        for data in (rows[:-1], rows+[rows[1]],
                     [rows[0],dict(rows[1],prompt='different wording'),*rows[2:]],
                     [rows[0],dict(rows[1],session_id='do not publish'),*rows[2:]]):
            with self.assertRaises(ValueError):
                pilot.validate(data)
