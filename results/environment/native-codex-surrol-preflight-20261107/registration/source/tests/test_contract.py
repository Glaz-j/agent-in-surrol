"""No native imports, provider requests, or simulator construction."""
import contextlib,io,json,os,sys,tempfile,time,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import plan,runner,supervisor,settings

class Tests(unittest.TestCase):
    def test_default_entries_do_not_dispatch(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'plan.json';p.write_text('{}')
            for module,extra in [(runner,['--owner','unused']),(supervisor,[])]:
                args=['entry','--plan',str(p),'--expected-plan-sha256','x']+extra
                with patch.object(sys,'argv',args),patch.object(module,'verify',return_value={}),patch.object(module,'execute',side_effect=AssertionError('dispatch forbidden')),contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(module.main(),0)
    def test_immutable_claim_file(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'claim.json';plan.write_new(p,{'a':1})
            with self.assertRaises(FileExistsError):plan.write_new(p,{'a':2})
            self.assertEqual(json.loads(p.read_text()),{'a':1})
    def test_resource_thresholds_and_environment(self):
        row={'time_unix':time.time(),'avail_phys_bytes':int(3.49*2**30),'owned_workers':[]}
        with patch.object(supervisor,'available_memory',return_value=3*2**30),patch.object(supervisor,'port_closed',return_value=True):
            self.assertFalse(supervisor.admission(row)['admitted'])
        with patch.dict(os.environ,{'OPENAI_API_KEY':'fake-secret','HTTP_PROXY':'http://invalid','CODEX_HOME':'old'}):
            env=settings.clean_environment('/tmp/new-owned')
            self.assertFalse(any(k in env for k in ('OPENAI_API_KEY','HTTP_PROXY','CODEX_HOME')))
    def test_existing_unit_is_never_stopped(self):
        with tempfile.TemporaryDirectory() as d,patch.object(supervisor,'show',return_value={'properties':{'LoadState':'loaded'}}),patch.object(supervisor,'run',side_effect=AssertionError('must not mutate unit')):
            with self.assertRaisesRegex(RuntimeError,'already_exists'):
                supervisor.supervise({'out':d,'monitor_heartbeat':str(Path(d)/'monitor')},{},unit='existing',host_heartbeat='unused')
    def test_kernel_lock_refuses_second_owner(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'lock'
            with supervisor.lock(p):
                with self.assertRaises(BlockingIOError):
                    with supervisor.lock(p):pass
    def test_runner_rejects_admission_or_wrong_cgroup_before_credentials(self):
        with tempfile.TemporaryDirectory() as d:
            out=Path(d);owner=out/'owner.json';owner.write_text('{}');h=plan.file_hash(owner)
            plan.write_new(out/'owner-binding.json',{'path':str(owner),'sha256':h});plan.write_new(out/'claim.json',{'plan_sha256':'p'})
            plan.write_new(out/'admission.json',{'admitted':False})
            identity={'run_root':d,'unit_name':'expected.service'}
            with self.assertRaisesRegex(ValueError,'admission_not_granted'):runner.supervised_admission(identity,'p',owner,h)
            (out/'admission.json').write_text('{"admitted":true}');plan.write_new(out/'launch-permit.json',{})
            with self.assertRaisesRegex(ValueError,'not_in_owned_cgroup'):runner.supervised_admission(identity,'p',owner,h)
            self.assertFalse((out/'credentials').exists())
    def test_runner_rejects_reused_home(self):
        with tempfile.TemporaryDirectory() as d:
            out=Path(d);owner=out/'owner.json';owner.write_text('{}');h=plan.file_hash(owner)
            plan.write_new(out/'owner-binding.json',{'path':str(owner),'sha256':h});plan.write_new(out/'claim.json',{'plan_sha256':'p'})
            plan.write_new(out/'admission.json',{'admitted':True});plan.write_new(out/'service-spec.json',{})
            scope='/user.slice/user-1000.slice/user@1000.service/app.slice/owned.service'
            plan.write_new(out/'launch-permit.json',dict(cgroup=scope,guard_pid=42,deadline_monotonic=time.monotonic()+10,spec_sha256=plan.file_hash(out/'service-spec.json')))
            home=out/'home';home.mkdir();(home/'old.txt').write_text('old')
            original=Path.read_text
            def read(path,*a,**kw):return '0::'+scope if str(path)=='/proc/self/cgroup' else original(path,*a,**kw)
            with patch.object(Path,'read_text',read),patch.object(runner.os,'getppid',return_value=42),patch.dict(os.environ,{'HOME':str(home)}):
                with self.assertRaisesRegex(ValueError,'not_fresh_private_HOME'):runner.supervised_admission({'run_root':d,'unit_name':'owned.service'},'p',owner,h)
    def test_exact_native_configuration(self):
        c=settings.CONTRACT;self.assertEqual((c['budget_s'],c['outer_s'],c['max_turns'],c['max_http_attempts'],c['max_attempts']),(180,210,4,8,1))
        config=settings.codex_config(12345)
        self.assertIn('stream_idle_timeout_ms=300000',config);self.assertEqual(config.count('[mcp_servers.'),1)
        self.assertNotIn('FAKE_ONLY',config);self.assertIn('request_max_retries=0',config)
        self.assertEqual(settings.bridge_command('unique.py','private.token','private-audit')[-2:],['--audit-max-bytes','16777216'])

if __name__=='__main__':unittest.main()
