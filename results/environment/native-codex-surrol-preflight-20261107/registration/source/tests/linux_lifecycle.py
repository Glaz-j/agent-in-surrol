"""One benign detached-process cgroup fixture, stopped by stale owner heartbeat."""
import json,os,sys,time,uuid
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import plan,supervisor,settings
def main():
    out=Path('/tmp')/('native-live-lifecycle-'+uuid.uuid4().hex);out.mkdir(mode=0o700)
    host=out/'host.jsonl';supervisor.append(host,dict(time_unix=time.time(),avail_phys_bytes=8*2**30))
    code='import subprocess,time,json,os;from pathlib import Path;p=subprocess.Popen(["/usr/bin/python3","-c","import time;time.sleep(60)"],start_new_session=True);Path("descendant.json").write_text(json.dumps({"pid":p.pid,"sid":os.getsid(p.pid)}));time.sleep(60)'
    spec=dict(out=str(out),command=['/usr/bin/python3','-B','-c',code],host_heartbeat=str(host),monitor_heartbeat=str(out/'monitor.jsonl'),
        deadline_monotonic=time.monotonic()+6,runtime_max_s=6,heartbeat_stale_s=1,
        windows_stop_bytes=settings.CONTRACT['windows_stop_bytes'],wsl_stop_bytes=settings.CONTRACT['wsl_stop_bytes'])
    unit='pyrua-native-live-test-'+uuid.uuid4().hex+'.service'
    result=supervisor.supervise(spec,settings.clean_environment(out),unit=unit,host_heartbeat=str(host))
    finish=json.loads((out/'service-finish.json').read_text());desc=json.loads((out/'descendant.json').read_text())
    assert finish['reason']=='host_heartbeat_stale' and result['linux_cleanup_complete']
    assert desc['pid']==desc['sid'] and not Path('/proc',str(desc['pid'])).exists()
    evidence=Path(__file__).parent/'evidence';evidence.mkdir(exist_ok=True)
    record=dict(schema='native-live-Linux-owned-cgroup-fixture-v1',passed=True,out=str(out),unit=unit,result=result,service_finish=finish,
        descendant=desc,implementation=plan.implementation(),real_api_requests=0,simulator_boots=0,
        evidence_sha256={p.name:plan.file_hash(p) for p in out.iterdir() if p.is_file()})
    plan.write_new(evidence/'linux-proof-final.json',record);print(json.dumps({'passed':True,'out':str(out)}))
if __name__=='__main__':main()
