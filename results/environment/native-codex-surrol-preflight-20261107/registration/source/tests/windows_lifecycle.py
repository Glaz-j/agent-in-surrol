"""One benign hidden Windows sleeper, no proxy/config/token reads and no API/simulator."""
import json,os,subprocess,sys,time
from pathlib import Path
import psutil
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import windows_owner as owner
def main():
    out=Path(__file__).parent/'evidence/windows-final';out.mkdir(parents=True)
    script=out/'unique-benign-worker.py';script.write_text('import time\ntime.sleep(60)\n',encoding='utf-8')
    config=out/'nonexistent-fake-config.yaml'
    proc=subprocess.Popen([sys.executable,'-u',str(script),'--worker-config',str(config)],creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        time.sleep(.15);p=psutil.Process(proc.pid)
        identity=dict(pid=proc.pid,created=p.create_time(),exe=p.exe(),script=str(script),config=str(config))
        mismatch=owner.cleanup_worker({**identity,'created':identity['created']+1})
        assert mismatch['ownership_mismatch'] and proc.poll() is None
        found=owner.owned_workers(script,config,sys.executable)
        assert any(x['pid']==proc.pid and x['created']==identity['created'] for x in found)
        cleanup=owner.cleanup_worker(identity);proc.wait(timeout=3)
        assert cleanup['reaped'] and not owner.owned_workers(script,config,sys.executable)
        implementation={p.relative_to(ROOT).as_posix():owner.sha(p) for p in list(ROOT.glob('*.py'))+list((ROOT/'frozen').glob('*.py'))}
        result=dict(schema='native-live-Windows-owned-worker-fixture-v1',passed=True,identity=identity,mismatch_refused=mismatch,
            cleanup=cleanup,implementation=implementation,real_api_requests=0,simulator_boots=0,config_contents_read=False)
        owner.write_new(out/'proof.json',result);print(json.dumps({'passed':True,'proof':str(out/'proof.json')}))
    finally:
        if proc.poll() is None:proc.kill();proc.wait(timeout=3)
if __name__=='__main__':main()
