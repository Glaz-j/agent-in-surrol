"""Check evidence joins using the immutable 1,500-attempt prefix; no model runs."""
import copy,hashlib,json,tempfile,unittest
from pathlib import Path
from scripts.analyze_agent_evaluation import analyze
from scripts.summarize_agent_evaluation_phases import summarize
from scripts.tabulate_agent_evaluation_diagnostics import tabulate_diagnostics
ROOT=Path(__file__).resolve().parents[1]

class DiagnosticTableTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.index=json.loads((ROOT/'results/agent-evaluation-outcomes-1500-v1-20261117/outcomes.json').read_bytes())
        report=json.loads((ROOT/'results/agent-evaluation-formal-v1-20261117/aggregate.json').read_bytes())
        ids={r['case']['id'] for r in cls.index['rows']}
        report['rows']=[r for r in report['rows'] if r['case']['id'] in ids]
        report['batches']=cls.index['batches']
        report['groups']=[g for g in report['groups'] if g['panel']=='B0']
        report['full_matrix_audited']=False
        cls.analysis=analyze(report)
        cls.phases=summarize(report,cls.index)
        cls.codeact=json.loads((ROOT/'results/agent-evaluation-codeact-block-audit-1500-v1-20261117/audit.json').read_bytes())

    def prepare(self,folder,change=None):
        values={k:copy.deepcopy(v) for k,v in dict(analysis=self.analysis,phases=self.phases,outcomes=self.index,codeact=self.codeact).items()}
        raw=(json.dumps(values['outcomes'],indent=2)+'\n').encode()
        values['phases']['outcome_index_sha256']=hashlib.sha256(raw).hexdigest()
        if change:change(values)
        paths={}
        for k,v in values.items():
            paths[k]=folder/(k+'.json')
            paths[k].write_bytes((json.dumps(v,indent=2)+'\n').encode())
        return [paths[k] for k in ('analysis','phases','outcomes','codeact')]

    def test_real_prefix_complete_review_and_trace_join(self):
        with tempfile.TemporaryDirectory() as temp:
            out=Path(temp)/'tables'
            manifest=tabulate_diagnostics(*self.prepare(Path(temp)),out,interim=True)
            self.assertEqual(manifest['audited_episodes'],1500)
            self.assertEqual(len(manifest['outputs']),5)
            self.assertIn('B0 & 1500 & 1435 & 50 & 14 & 1 & 0',(out/'terminal-categories.tex').read_text())

    def test_mismatched_evidence_and_unreviewed_cases_rejected(self):
        controls=[
            (lambda v:v['phases'].update(outcome_index_sha256='0'*64),'phase/outcome'),
            (lambda v:v['codeact'].update(episodes_with_mapping_mismatch=1),'CodeAct'),
            (lambda v:v['outcomes'].update(cause_review_complete=False),'review incomplete'),
            (lambda v:v['phases'].update(audited_episodes=1499),'coverage'),
            (lambda v:v['codeact']['rows'].pop(),'CodeAct'),
            (lambda v:v['codeact']['rows'][0]['source'].update(archive_sha256='0'*64),'archive identity'),
            (lambda v:v['analysis']['groups'][0].update(attempted=99),'group counts'),
        ]
        for change,message in controls:
            with self.subTest(message=message),tempfile.TemporaryDirectory() as temp:
                with self.assertRaisesRegex(ValueError,message):
                    tabulate_diagnostics(*self.prepare(Path(temp),change),Path(temp)/'tables',interim=True)

    def test_partial_prefix_cannot_become_final_tables(self):
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaisesRegex(ValueError,'complete matrix'):
                tabulate_diagnostics(*self.prepare(Path(temp)),Path(temp)/'tables')

if __name__=='__main__':unittest.main()
