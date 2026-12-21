import unittest
from policy import apply_lineage, evaluate


class ProfileTests(unittest.TestCase):
    def finding(self, component, disposition='permitted', action='train', **kwargs):
        return dict(component=component, action=action, id=component+'/'+action,
                    disposition=disposition, context={}, evidence='fixture:clause1',
                    rationale='fixture use', **kwargs)

    def run_filter(self, parts, findings, action='train', **kwargs):
        profile = dict(actions=[action], obligations=[], actor='company')
        profile.update(kwargs)
        table = {}
        for f in findings:
            table.setdefault((f['component'], f['action']), []).append(f)
        return evaluate(parts,profile,table)[0]

    def test_mixed_wrapper_and_repeated_history(self):
        findings = [self.finding('wrapper'),self.finding('quote','prohibited')]
        self.assertEqual(self.run_filter(['wrapper','quote','quote'],findings),'exclude')
        self.assertEqual(self.run_filter(['wrapper','tool_output'],findings),'hold')

    def test_institution(self):
        f = self.finding('agreement')
        f['context'] = dict(actor='university')
        self.assertEqual(self.run_filter(['agreement'],[f]),'hold')
        self.assertEqual(self.run_filter(['agreement'],[f],actor='university'),'include')

    def test_conflict_and_scoped_supersession(self):
        old = self.finding('source','unknown')
        new = dict(self.finding('source'),id='new',context={'actor':'university'})
        self.assertEqual(self.run_filter(['source'],[old,new],actor='university'),'hold')
        new['supersedes'] = [old['id']]
        self.assertEqual(self.run_filter(['source'],[old,new],actor='university'),'include')
        self.assertEqual(self.run_filter(['source'],[old,new]),'hold')

    def test_noncommercial_and_teacher(self):
        conditions = ['noncommercial use']
        f = self.finding('nc','conditional',conditions=conditions)
        self.assertEqual(self.run_filter(['nc'],[f]),'hold')
        self.assertEqual(self.run_filter(['nc'],[f],obligations=conditions),'include')
        model = self.finding('teacher','conditional','distill',conditions=['pass on model terms'])
        self.assertEqual(self.run_filter(['teacher'],[model],'distill'),'hold')
        self.assertEqual(self.run_filter(['teacher'],[model],'distill',obligations=['pass on model terms']),'include')

    def test_physical_coverage_including_unsampled_tail(self):
        spans = [dict(start=0,end=100,component='book')]
        dep = dict(start=10,end=80,owner='book',example='r1',evidence='fixture:row1',
                   parts=[dict(component='quote',role='previous assistant message')])
        split = apply_lineage(spans,[dep],{'book','quote'})
        self.assertEqual([(s['start'],s['end']) for s in split],[(0,10),(10,80),(80,100)])
        with self.assertRaises(ValueError):
            apply_lineage(spans,[dep,dep],{'book','quote'})

    def test_factual_flan_named_tasks(self):
        from factual_flan import family
        self.assertEqual(family('niv2__task1564_triviaqa_answer_generation.parquet'),'TriviaQA')
        self.assertEqual(family('t0__kilt_tasks_hotpotqa_straighforward_qa.parquet'),'HotpotQA/KILT')
        with self.assertRaises(ValueError):
            family('t0__unknown_questions.parquet')

    def test_faroese_scope(self):
        from build import findings_for
        c = dict(name='dfm16-fo-en-synthetic-r1', review='pending redistribution terms',
                 provenance='fixture', repositories=[], revision=None, cards={})
        findings = list(findings_for('fo',c,'cardref'))
        self.assertEqual(self.run_filter(['fo'],findings,'redistribute_tokens'),'hold')
        self.assertEqual(next(f for f in findings if f['action']=='redistribute_tokens')['reason'],
                         'faroese_redistribution_hold')


if __name__ == '__main__':
    unittest.main()
