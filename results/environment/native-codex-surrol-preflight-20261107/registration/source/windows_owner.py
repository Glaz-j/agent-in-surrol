"""Windows owner: prepare by default; --run is the only real-dispatch boundary.

No token/config contents are read here. Only precisely identified children may be reaped.
"""
from __future__ import annotations
import argparse,contextlib,ctypes,hashlib,json,os,subprocess,time
from pathlib import Path
import psutil
from settings import CONTRACT,WINDOWS_CONFIG,WINDOWS_EXE

ROOT=Path(__file__).resolve().parent
REPO=ROOT.parents[1]
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def digest(value):return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
def write_new(path,value):
    with Path(path).open('x',encoding='utf-8') as f:json.dump(value,f,indent=2)
def norm(value):return os.path.normcase(os.path.abspath(value))

class Memory(ctypes.Structure):
    _fields_=[('length',ctypes.c_ulong),('load',ctypes.c_ulong)]+[(n,ctypes.c_ulonglong) for n in
        ('total_phys','avail_phys','total_pagefile','avail_pagefile','total_virtual','avail_virtual','avail_extended')]
def memory_sample():
    value=Memory();value.length=ctypes.sizeof(value)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(value)):raise OSError('memory_status_failed')
    return dict(avail_phys_bytes=value.avail_phys,total_phys_bytes=value.total_phys,avail_pagefile_bytes=value.avail_pagefile)

def matches(proc,script,config,exe=WINDOWS_EXE):
    command=proc.cmdline()
    if norm(proc.exe())!=norm(exe) or not any(norm(x)==norm(script) for x in command):return False
    if command.count('--worker-config')!=1:return False
    index=command.index('--worker-config')
    return index+1<len(command) and norm(command[index+1])==norm(config)

def owned_workers(script,config,exe=WINDOWS_EXE):
    rows=[]
    for proc in psutil.process_iter(['pid','name']):
        if (proc.info['name'] or '').lower()!='python.exe':continue
        try:
            if matches(proc,script,config,exe):rows.append(dict(pid=proc.pid,created=proc.create_time(),exe=proc.exe(),
                script=str(script),config=str(config),command=proc.cmdline()))
        except (psutil.NoSuchProcess,psutil.AccessDenied):pass
    return rows

def cleanup_worker(identity,*,timeout=3):
    """Never terminate a process after any ownership or creation-time mismatch."""
    try:
        proc=psutil.Process(identity['pid'])
        if proc.create_time()!=identity['created'] or not matches(proc,identity['script'],identity['config'],identity['exe']):
            return dict(pid=identity['pid'],ownership_mismatch=True,terminated=False)
        proc.terminate();killed=False
        try:proc.wait(timeout)
        except psutil.TimeoutExpired:proc.kill();proc.wait(timeout);killed=True
        return dict(pid=identity['pid'],fallback_termination=True,kill_escalation=killed,reaped=True)
    except psutil.NoSuchProcess:return dict(pid=identity['pid'],already_exited=True,fallback_termination=False)

@contextlib.contextmanager
def owner_lock(path):
    import msvcrt
    with Path(path).open('a+b') as f:
        if f.tell()==0:f.write(b'0');f.flush()
        f.seek(0);msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
        try:yield
        finally:f.seek(0);msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)

def validate_plan(path,expected):
    plan=json.loads(Path(path).read_text(encoding='utf-8'));identity=plan['identity']
    if digest(identity)!=plan.get('plan_sha256') or plan['plan_sha256']!=expected:raise ValueError('plan_hash_mismatch')
    if identity['contract']!=CONTRACT or not identity['readiness']['ready']:raise ValueError('plan_not_ready_or_contract_changed')
    files=list(ROOT.glob('*.py'))+list((ROOT/'frozen').glob('*.py'))
    actual={p.relative_to(ROOT).as_posix():sha(p) for p in files}
    if actual!=identity['implementation']:raise ValueError('Windows_launcher_source_drift')
    if sha(REPO/'scripts/codex_proxy_bridge.py')!=identity['sources']['scripts/codex_proxy_bridge.py']:raise ValueError('bridge_source_drift')
    out=Path(identity['owner_windows_root']).resolve()
    if out.parent!=ROOT/'owners' or out.name!=identity['run_id']:raise ValueError('unexpected_owner_workspace')
    return plan

def execute(plan_path,expected):
    if os.name!='nt':raise RuntimeError('Windows_owner_requires_Windows')
    plan=validate_plan(plan_path,expected);identity=plan['identity'];out=Path(identity['owner_windows_root'])
    with owner_lock(ROOT/'.owner.lock'):
        out.parent.mkdir(exist_ok=True);out.mkdir() # Immutable one-shot owner claim, no resume.
        worker=out/'codex_proxy_bridge.py'
        with worker.open('xb') as f:f.write((REPO/'scripts/codex_proxy_bridge.py').read_bytes())
        if sha(worker)!=identity['sources']['scripts/codex_proxy_bridge.py']:raise ValueError('unique_worker_copy_hash')
        owner=dict(plan_sha256=expected,owner_pid=os.getpid(),owner_created=psutil.Process().create_time(),
            windows_worker_script=str(worker),worker_source_sha256=sha(worker),windows_python=WINDOWS_EXE,windows_config_path=WINDOWS_CONFIG,
            host_heartbeat=identity['owner_linux_root']+'/windows-heartbeat.jsonl',credential_bytes_read=False)
        write_new(out/'owner.json',owner)
        initial=owned_workers(worker,WINDOWS_CONFIG)
        if initial:write_new(out/'blocked.json',{'reason':'existing_unique_worker','dispatched':False});return 2
        linux_plan='/mnt/e/'+str(Path(plan_path).resolve()).split(':',1)[1].lstrip('\\/').replace('\\','/')
        command=['wsl','-d','Ubuntu-22.04','-u','robotics','--',identity['environment']['python_executable'],'-B',
            identity['repository']+'/_internal/native_codex_live/supervisor.py','--plan',linux_plan,'--owner',identity['owner_linux_root']+'/owner.json',
            '--expected-plan-sha256',expected,'--run']
        child=None;seen={};seq=0;start=time.monotonic();errors=[];fallback=[]
        with (out/'windows-heartbeat.jsonl').open('x',encoding='utf-8') as heartbeat,(out/'supervisor.log').open('xb') as log:
            try:
                while child is None or child.poll() is None:
                    workers=owned_workers(worker,WINDOWS_CONFIG)
                    for item in workers:seen[(item['pid'],item['created'])]=item
                    row=dict(memory_sample(),seq=seq,time_unix=time.time(),plan_sha256=expected,owner_pid=os.getpid(),owned_workers=workers)
                    heartbeat.write(json.dumps(row)+'\n');heartbeat.flush()
                    if child is None:child=subprocess.Popen(command,stdout=log,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
                    if time.monotonic()-start>270:raise TimeoutError('Windows_outer_owner_deadline')
                    seq+=1;time.sleep(.5)
            except BaseException as exc:errors.append(type(exc).__name__)
            finally:
                # The known owned unit is stopped only after the Linux supervisor has established ownership.
                # On owner failure, heartbeat loss is an independent <=3s stop path.
                try:
                    if child is not None and child.poll() is None:
                        stop=['wsl','-d','Ubuntu-22.04','-u','robotics','--',identity['environment']['python_executable'],'-B',
                            identity['repository']+'/_internal/native_codex_live/supervisor.py','--plan',linux_plan,
                            '--expected-plan-sha256',expected,'--stop-owned']
                        try:
                            result=subprocess.run(stop,capture_output=True,timeout=18,creationflags=subprocess.CREATE_NO_WINDOW)
                            write_new(out/'emergency-unit-stop.json',{'exit_code':result.returncode,'command':stop})
                        except BaseException as exc:errors.append('Linux_stop_'+type(exc).__name__)
                        try:child.wait(timeout=18)
                        except subprocess.TimeoutExpired:
                            child.terminate();child.wait(timeout=5);errors.append('WSL_controller_fallback_terminated')
                except BaseException as exc:errors.append('Linux_controller_cleanup_'+type(exc).__name__)
                finally:
                    # Always reached even if Linux stop or WSL process cleanup failed.
                    deadline=time.monotonic()+3
                    while time.monotonic()<deadline and owned_workers(worker,WINDOWS_CONFIG):time.sleep(.1)
                    for item in owned_workers(worker,WINDOWS_CONFIG):seen[(item['pid'],item['created'])]=item
                    for item in seen.values():
                        try:
                            result=cleanup_worker(item)
                            if result.get('fallback_termination') or result.get('ownership_mismatch'):fallback.append(result)
                        except BaseException as exc:errors.append('Windows_worker_cleanup_'+type(exc).__name__)
                    remaining=owned_workers(worker,WINDOWS_CONFIG)
        result=dict(plan_sha256=expected,supervisor_exit_code=None if child is None else child.returncode,errors=errors,
            owned_workers_observed=list(seen.values()),windows_fallback_actions=fallback,remaining_owned_workers=remaining,
            windows_cleanup_complete=not remaining and not any(x.get('ownership_mismatch') for x in fallback) and not any(x.startswith('Windows_worker_cleanup_') for x in errors),
            wall_s=time.monotonic()-start,heartbeat_samples=seq,credential_bytes_read=False)
        write_new(out/'owner-result.json',result)
        print(json.dumps({'owner_result':str(out/'owner-result.json'),'supervisor_exit_code':result['supervisor_exit_code'],
            'windows_cleanup_complete':result['windows_cleanup_complete'],'fallback_actions':len(fallback)}))
        return 0 if result['windows_cleanup_complete'] and result['supervisor_exit_code']==0 and not errors else 2

def main():
    p=argparse.ArgumentParser();p.add_argument('--plan',type=Path,required=True);p.add_argument('--expected-plan-sha256',required=True);p.add_argument('--run',action='store_true');a=p.parse_args()
    validate_plan(a.plan,a.expected_plan_sha256)
    if not a.run:print(json.dumps({'verified_only':True,'services_started':False,'credentials_read':False}));return 0
    return execute(a.plan,a.expected_plan_sha256)

if __name__=='__main__':raise SystemExit(main())
