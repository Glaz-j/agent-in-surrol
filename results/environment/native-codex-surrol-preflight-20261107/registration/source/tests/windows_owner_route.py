"""Real owner finally path with a benign Windows child and an injected WSL-stop failure.

Only test seams are replaced: plan loader, copied worker bytes, WSL controller,
and the second memory read. No bridge, provider, config read or simulator runs.
"""
import hashlib,json,subprocess,sys
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import windows_owner as owner

class Controller:
    returncode=None
    def poll(self):return self.returncode
    def wait(self,timeout=None):self.returncode=0;return 0
    def terminate(self):self.returncode=-15

def main():
    base=Path(__file__).parent/'evidence/windows-owner-route-final';base.mkdir()
    private=base/'owner';plan_path=base/'synthetic-plan.json';script=private/'codex_proxy_bridge.py'
    benign=b'import time\ntime.sleep(60)\n';source_sha=hashlib.sha256(benign).hexdigest()
    identity=dict(owner_windows_root=str(private),owner_linux_root='/tmp/synthetic-owner-route',sources={'scripts/codex_proxy_bridge.py':source_sha},
        environment={'python_executable':'/unused/test-only'},repository='/unused/test-only',unit_name='never-launched-test.service')
    synthetic={'identity':identity,'plan_sha256':'synthetic-no-model-no-sim'};plan_path.write_text(json.dumps(synthetic))
    original_read=Path.read_bytes;original_popen=subprocess.Popen;original_memory=owner.memory_sample
    children=[];reads=[]
    def read(path):
        if path==owner.REPO/'scripts/codex_proxy_bridge.py':return benign
        return original_read(path)
    def popen(command,**kwargs):
        assert command[0]=='wsl'
        child=original_popen([sys.executable,'-u',str(script),'--worker-config',owner.WINDOWS_CONFIG],creationflags=subprocess.CREATE_NO_WINDOW)
        children.append(child);return Controller()
    def memory():
        reads.append(1)
        if len(reads)>1:raise RuntimeError('synthetic_owner_monitor_loss')
        return original_memory()
    try:
        with patch.object(owner,'validate_plan',return_value=synthetic),patch.object(Path,'read_bytes',read),\
             patch.object(owner.subprocess,'Popen',side_effect=popen),patch.object(owner,'memory_sample',side_effect=memory),\
             patch.object(owner.subprocess,'run',side_effect=subprocess.TimeoutExpired('synthetic-stop',18)):
            code=owner.execute(plan_path,synthetic['plan_sha256'])
        result=json.loads((private/'owner-result.json').read_text())
        assert code==2 and result['windows_cleanup_complete'] and not result['remaining_owned_workers']
        assert 'Linux_stop_TimeoutExpired' in result['errors']
        assert len(result['windows_fallback_actions'])==1 and result['windows_fallback_actions'][0]['reaped']
        for child in children:child.wait(timeout=3)
        implementation={p.relative_to(ROOT).as_posix():owner.sha(p) for p in list(ROOT.glob('*.py'))+list((ROOT/'frozen').glob('*.py'))}
        proof=dict(schema='native-live-Windows-owner-finally-fixture-v1',passed=True,owner_exit_code=code,
            owner_result=result,implementation=implementation,real_api_requests=0,simulator_boots=0,real_config_contents_read=False,
            substitutions=['synthetic plan','benign copied-worker bytes','mock WSL controller','synthetic second memory-read error','synthetic emergency-stop timeout'])
        owner.write_new(base/'proof.json',proof);print(json.dumps({'passed':True,'proof':str(base/'proof.json')}))
    finally:
        for child in children:
            if child.poll() is None:child.kill();child.wait(timeout=3)

if __name__=='__main__':main()
