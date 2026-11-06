"""One-shot Linux owner. Default is verification only; no service or simulator start."""
from __future__ import annotations
import argparse,contextlib,fcntl,json,os,socket,subprocess,time
from pathlib import Path
from settings import *
from plan import verify,write_new,file_hash
from service_guard import latest,available_memory

def run(command,timeout=12):
    p=subprocess.run(command,capture_output=True,text=True,timeout=timeout)
    return dict(command=command,exit_code=p.returncode,stdout=p.stdout,stderr=p.stderr)

def show(unit):
    names=('LoadState','MainPID','ActiveState','SubState','Result','ControlGroup','MemoryMax','MemorySwapMax','TasksMax','RuntimeMaxUSec','KillMode','ExecStart')
    r=run(['systemctl','--user','show',unit]+['-p'+k for k in names]);r['properties']=dict(s.split('=',1) for s in r['stdout'].splitlines() if '=' in s);return r

def sample(cgroup):
    root=Path('/sys/fs/cgroup')/cgroup.lstrip('/')
    if not cgroup.startswith('/user.slice/user-1000.slice/user@1000.service/'):raise ValueError('not_owned_user_cgroup')
    row={'path':str(root),'processes':{}}
    for name in ('cgroup.procs','memory.current','memory.peak','memory.max','memory.swap.max','memory.events','pids.max'):
        try:row[name]=(root/name).read_text().strip()
        except FileNotFoundError:row[name]=None
    for pid in (row['cgroup.procs'] or '').split():
        try:
            p=Path('/proc')/pid;stat=(p/'stat').read_text()
            row['processes'][pid]={'stat':stat,'cmdline':(p/'cmdline').read_bytes().decode().split('\0')[:-1],
                'pgid':os.getpgid(int(pid)),'sid':os.getsid(int(pid))}
        except (OSError,ProcessLookupError):pass
    return row

def append(path,value):
    with Path(path).open('a') as f:f.write(json.dumps(value)+'\n');f.flush()

def port_closed(port):
    with socket.socket() as s:s.settimeout(.2);return s.connect_ex(('127.0.0.1',port))!=0

@contextlib.contextmanager
def lock(path):
    with Path(path).open('a+b') as f:
        fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        try:yield
        finally:fcntl.flock(f,fcntl.LOCK_UN)

def admission(host):
    errors=[]
    if time.time()-host['time_unix']>2:errors.append('host_heartbeat_not_fresh')
    if host['avail_phys_bytes']<CONTRACT['windows_admission_bytes']:errors.append('Windows_free_below_3.5GiB')
    wsl=available_memory()
    if wsl<CONTRACT['wsl_admission_bytes']:errors.append('WSL_available_below_2.5GiB')
    if not port_closed(18318):errors.append('18318_already_owned')
    if host.get('owned_workers'):errors.append('prior_owned_worker_present')
    return {'admitted':not errors,'reasons':errors,'windows':host,'wsl_available_bytes':wsl}

def validate_owner(identity,owner):
    expected=identity['owner_windows_root']+'\\codex_proxy_bridge.py'
    if owner['windows_worker_script']!=expected or owner['worker_source_sha256']!=identity['sources']['scripts/codex_proxy_bridge.py']:
        raise ValueError('owner_worker_identity_mismatch')
    if owner['windows_python']!=identity['windows_python'] or owner['windows_config_path']!=identity['windows_cpa_config_path']:
        raise ValueError('owner_exe_or_config_mismatch')
    if owner['host_heartbeat']!=identity['owner_linux_root']+'/windows-heartbeat.jsonl':raise ValueError('owner_heartbeat_path_mismatch')
    if file_hash(Path(identity['owner_linux_root'])/'codex_proxy_bridge.py')!=owner['worker_source_sha256']:raise ValueError('unique_worker_copy_drift')

def supervise(spec,environment,*,unit,host_heartbeat,owner_expected=None):
    """Shared controller used by a benign cgroup lifecycle fixture and the real entry point."""
    out=Path(spec['out']);monitor=Path(spec['monitor_heartbeat']);started=time.monotonic();cg='';seen={};samples=[];reason=None;launched=False
    prior=show(unit)
    if prior['properties'].get('LoadState') not in (None,'not-found'):raise RuntimeError('unit_name_already_exists_do_not_touch')
    append(monitor,{'time_unix':time.time()});write_new(out/'service-spec.json',spec)
    launch=['systemd-run','--user','--quiet','--unit='+unit,'--service-type=exec','--working-directory='+str(out),'--nice=15',
        '-p','MemoryAccounting=yes','-p','MemoryMax='+str(CONTRACT['memory_max_bytes']),'-p','MemorySwapMax=0',
        '-p','TasksMax=128','-p','RuntimeMaxSec='+str(spec['runtime_max_s']),'-p','KillMode=control-group',
        '-p','TimeoutStopSec=10','-p','SendSIGKILL=yes','-p','OOMPolicy=stop','/usr/bin/env','-i']
    launch += [k+'='+v for k,v in environment.items()]
    launch += ['/usr/bin/python3','-B',str(ROOT/'service_guard.py'),str(out/'service-spec.json')]
    try:
        result=run(launch);write_new(out/'unit-launch.json',result)
        if result['exit_code']:raise RuntimeError('unit_launch_failed')
        launched=True
        state=show(unit);write_new(out/'unit-initial.json',state);cg=state['properties']['ControlGroup']
        initial=sample(cg);write_new(out/'cgroup-initial.json',initial)
        if initial['memory.max']!=str(CONTRACT['memory_max_bytes']) or initial['memory.swap.max']!='0' or initial['pids.max']!='128':raise RuntimeError('cgroup_limits_not_applied')
        while True:
            append(monitor,{'time_unix':time.time()})
            row=sample(cg);row['time_unix']=time.time();row['wsl_available_bytes']=available_memory()
            host=latest(host_heartbeat);row['windows']=host
            samples.append(row);seen.update(row['processes'])
            if not row['cgroup.procs']:break
            if time.monotonic()>=spec['deadline_monotonic']:reason='external_deadline';break
            if time.time()-host['time_unix']>CONTRACT['heartbeat_stale_s']:reason='host_heartbeat_lost';break
            if host['avail_phys_bytes']<CONTRACT['windows_stop_bytes']:reason='windows_physical_low';break
            if row['wsl_available_bytes']<CONTRACT['wsl_stop_bytes']:reason='wsl_available_low';break
            time.sleep(.1)
    except BaseException as exc:
        reason=type(exc).__name__
    finally:
        cleanup_start=time.monotonic()
        stop=run(['systemctl','--user','stop',unit],timeout=15) if launched else {'not_stopped':'launch_ownership_not_established'};state=show(unit)
        remaining=sample(cg) if cg else {};alive=[]
        for pid,old in seen.items():
            try:
                stat=Path('/proc',pid,'stat').read_text()
                if stat.split()[21]==old['stat'].split()[21]:alive.append(pid)
            except OSError:pass
        ports=[{'name':'owned_bridge_18318','port':18318,'closed':port_closed(18318)}] if owner_expected is not None else []
        for name,field in [('guard-endpoint.json','port'),('mcp-capability-observation.json','url')]:
            file=out/name
            if file.exists():
                value=json.loads(file.read_text())[field];port=int(value.split(':')[2].split('/')[0]) if field=='url' else value
                ports.append({'name':name,'port':port,'closed':port_closed(port)})
        cleanup=dict(unit=state,stop=stop,cgroup=remaining,observed_pids_alive=alive,ports=ports,
            linux_complete=launched and not alive and not remaining.get('cgroup.procs') and state['properties'].get('MainPID')=='0' and all(x['closed'] for x in ports),
            windows_cleanup='separately verified by Windows owner; Linux cgroup is not proof of Windows process exit',
            wall_s=time.monotonic()-cleanup_start)
        write_new(out/'linux-cleanup.json',cleanup);write_new(out/'resource-samples.json',samples)
    result=dict(reason=reason,wall_s=time.monotonic()-started,linux_cleanup_complete=cleanup['linux_complete'],
        sampled_memory_peak_bytes=max((int(r.get('memory.peak') or 0) for r in samples),default=0),
        native_result_present=(out/'episode/result.json').exists(),missing_terminal_is_not_success=True)
    write_new(out/'execution.json',result);return result

def execute(plan,owner_path,expected_sha):
    identity=verify(plan,expected_sha);owner=json.loads(owner_path.read_text(encoding='utf-8'))
    if owner['plan_sha256']!=expected_sha:raise ValueError('owner_plan_hash_mismatch')
    validate_owner(identity,owner)
    with lock('/tmp/pyrua-native-surrol-codex-owner.lock'):
        out=Path(identity['run_root']);out.parent.mkdir(parents=True,exist_ok=True)
        out.mkdir(mode=0o700) # Permanent one-shot claim. No overwrite/resume, including interrupted attempts.
        os.umask(0o077);write_new(out/'plan.json',plan);write_new(out/'owner-binding.json',dict(path=str(owner_path),sha256=file_hash(owner_path)))
        write_new(out/'claim.json',dict(plan_sha256=expected_sha,supervisor_pid=os.getpid(),time_unix=time.time(),resume_supported=False))
        host=latest(owner['host_heartbeat']);gate=admission(host);write_new(out/'admission.json',gate)
        if not gate['admitted']:
            write_new(out/'blocked.json',{'dispatched':False,'reasons':gate['reasons']});return 2
        (out/'home').mkdir();(out/'cache').mkdir()
        command=[PYTHON,'-B',str(ROOT/'runner.py'),'--plan',str(out/'plan.json'),'--owner',str(owner_path),
            '--expected-owner-sha256',file_hash(owner_path),'--expected-plan-sha256',expected_sha,'--run']
        spec=dict(out=str(out),command=command,host_heartbeat=owner['host_heartbeat'],monitor_heartbeat=str(out/'monitor.jsonl'),
            deadline_monotonic=time.monotonic()+210,runtime_max_s=210,heartbeat_stale_s=3,
            windows_stop_bytes=CONTRACT['windows_stop_bytes'],wsl_stop_bytes=CONTRACT['wsl_stop_bytes'])
        result=supervise(spec,clean_environment(out),unit=identity['unit_name'],host_heartbeat=owner['host_heartbeat'],owner_expected=owner)
        return 0 if result['linux_cleanup_complete'] and result['native_result_present'] else 2

def stop_owned(identity,expected_sha):
    out=Path(identity['run_root']);claim=out/'claim.json';spec=out/'service-spec.json'
    if not claim.exists() or not spec.exists() or json.loads(claim.read_text()).get('plan_sha256')!=expected_sha:
        return {'stopped':False,'reason':'ownership_not_established'}
    state=show(identity['unit_name']);execution=state['properties'].get('ExecStart','')
    if str(spec) not in execution or str(ROOT/'service_guard.py') not in execution:
        return {'stopped':False,'reason':'unit_exec_identity_not_owned'}
    result=run(['systemctl','--user','stop',identity['unit_name']],timeout=15)
    return {'stopped':result['exit_code']==0,'command_result':result}

def main():
    p=argparse.ArgumentParser();p.add_argument('--plan',type=Path,required=True);p.add_argument('--owner',type=Path)
    p.add_argument('--expected-plan-sha256',required=True);m=p.add_mutually_exclusive_group();m.add_argument('--run',action='store_true');m.add_argument('--stop-owned',action='store_true');a=p.parse_args()
    plan=json.loads(a.plan.read_text(encoding='utf-8'));verify(plan,a.expected_plan_sha256)
    if a.stop_owned:print(json.dumps(stop_owned(plan['identity'],a.expected_plan_sha256)));return 0
    if not a.run:print(json.dumps({'verified_only':True,'dispatched':False}));return 0
    if a.owner is None:p.error('--owner is required with --run')
    return execute(plan,a.owner,a.expected_plan_sha256)

if __name__=='__main__':raise SystemExit(main())
