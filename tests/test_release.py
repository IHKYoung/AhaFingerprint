"""Checks on the fixed study rosters, independent of other local imports."""
from collections import Counter
import json
import unittest

import compare
import fp
import scoring


class PublishedResults(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.database = compare.fresh()
        cls.addClassCleanup(cls.database.close)
        cls.data = scoring.official(cls.database)

    def test_rebuild_every_generated_report(self):
        documents = {compare.MACHINE: json.dumps(self.data, indent=2, ensure_ascii=False)+'\n',
                     compare.RESULT: compare.markdown(self.data),
                     compare.QUIZ: compare.render_quiz(self.data)}
        for path, text in documents.items():
            with self.subTest(file=path.name):
                if path.read_text(encoding='utf-8') != text:
                    self.fail('Published output differs from a fresh build: '+path.name)

    def test_direct_intersection_on_every_test_query(self):
        selection = self.data['selection']
        text = {(s['name'],s['qid'],s['lang']): list(map(scoring.normalize, s['words']))
                for s in self.data['samples']+selection['samples']}
        for group in selection['comparisons']:
            for q in group['queries']:
                for label, score in q['scores'].items():
                    hits = sum(text[label,i,l][:2].count(text[q['name'],i,l][2]) for i,l in group['keys'])
                    self.assertEqual(hits/(2*len(group['keys'])),score)

    def test_reference_matrix_using_total_variation(self):
        names = self.data['models']
        freq = {(s['name'],s['qid'],s['lang']):Counter(map(scoring.normalize,s['words'][:2]))
                for s in self.data['samples']}
        for i,name in enumerate(names):
            for j,other in enumerate(names):
                delta=0
                for q,l in scoring.CELLS:
                    x,y=freq[name,q,l],freq[other,q,l]
                    delta+=sum(abs(x[word]-y[word]) for word in x.keys() | y.keys())
                self.assertEqual(1-delta/(4*len(scoring.CELLS)), self.data['matrix'][i][j])

    def test_survey_is_unscored_and_covers_all_original_prompts(self):
        actual = self.database.execute(
            "SELECT count(*) FROM prompts JOIN questions USING(qid) WHERE added_in<='1.2' "
            "AND NOT EXISTS (SELECT 1 FROM observations o WHERE o.qid=prompts.qid "
            "AND o.lang=prompts.lang AND o.variant=prompts.variant AND status='raw_only' AND first='')")
        self.assertEqual(actual.fetchone()[0],0)


if __name__ == '__main__':
    unittest.main()
