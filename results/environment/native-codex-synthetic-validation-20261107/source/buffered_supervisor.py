"""Sequential bounded units; owns only explicitly named fixture cgroups."""
from __future__ import annotations
import argparse,hashlib,json,os,socket,subprocess,sys,time
from pathlib import Path
from guard import latest
from wire import encoded,save
ROOT=Path(__file__).resolve().parent
PY='/home/robotics/projects/pyrua-surrol-compatible-env/bin/python'
REPO=Path('/mnt/e/so101/project_trials/pyrua-surrol')
BIN='/home/robotics/projects/pyrua-libero-paper-tools/codex-0.155.1/package/bin/codex'
CATALOG=REPO/'resources/external/PyRUA-Lean-main/src/pyrualean/codex-catalog-gpt-6-astra-fallback.json'

def run(command):
    p=subprocess.run(command,capture_output=True,text=True,timeout=8)
    return dict(command=command,exit_code=p.returncode,stdout=p.stdout,stderr=p.stderr)

def show(unit):
    r=run(['systemctl','--user','show',unit]+['-p'+x for x in ['MainPID','ActiveState','Result','ControlGroup','MemoryMax','MemorySwapMax','KillMode','RuntimeMaxUSec']])
    r['properties']=dict(line.split('=',1) for line in r['stdout'].splitlines() if '=' in line)
    return r

def sample(cg):
    root=Path('/sys/fs/cgroup')/cg.lstrip('/')
    result={'path':str(root),'processes':{}}
    for name in ('cgroup.procs','memory.current','memory.peak','memory.max','memory.swap.max','memory.events'):
        try: result[name]=(root/name).read_text().strip()
        except FileNotFoundError: result[name]=None
    for pid in (result['cgroup.procs'] or '').split():
        try:
            p=Path('/proc')/pid
            result['processes'][pid]={'stat':(p/'stat').read_text(),'cmdline':(p/'cmdline').read_bytes().decode().split('\0')[:-1],
                'pgid':os.getpgid(int(pid)),'sid':os.getsid(int(pid))}
        except (FileNotFoundError,ProcessLookupError): pass
    return result

def append(path,row):
    with path.open('a',encoding='utf-8') as f: f.write(json.dumps(row)+'\n');f.flush()

def closed(port):
    with socket.socket() as s:
        s.settimeout(.2);return s.connect_ex(('127.0.0.1',port))!=0

def execute(root,case,host,unit_suffix,*,test=False):
    out=root/case;out.mkdir()
    unit='pyrua-native-fake-'+unit_suffix+'-'+case+'.service'
    limit=64*2**20 if case=='hard_limit' else 1024*2**20
    deadline=8 if case in ('host_loss','monitor_loss') else (12 if case.startswith('hung_') else 30)
    hostfile=host
    if case=='host_loss':
        hostfile=out/'synthetic-host.jsonl';append(hostfile,dict(time_unix=time.time(),avail_phys_bytes=8*2**30,avail_pagefile_bytes=16*2**30))
    monitor=out/'monitor.jsonl';append(monitor,dict(time_unix=time.time()))
    command=[PY,'-B',str(ROOT/'guarded_worker.py'),'--out',str(out),'--case',case]
    if case=='hard_limit':command=['/usr/bin/python3','-B','-c','import time;time.sleep(1);a=[]\nwhile True: a.append(bytearray(1024*1024))']
    if case in ('host_loss','monitor_loss'):command=['/usr/bin/python3','-B','-c','import subprocess,time,os,json; p=subprocess.Popen(["/usr/bin/python3","-c","import time;time.sleep(600)"],start_new_session=True);print(p.pid,flush=True);time.sleep(600)']
    spec=dict(out=str(out),command=command,host=str(hostfile),monitor=str(monitor),timeout_s=deadline)
    save(out/'spec.json',encoded(spec))
    home=out/'home';home.mkdir()
    env={'PATH':str(Path(PY).parent)+':/usr/bin:/bin','HOME':str(home),'USER':'robotics','LOGNAME':'robotics','LANG':'C.UTF-8',
        'PYTHONPATH':str(REPO)+':'+str(REPO/'resources/external/PyRUA-Lean-main/src'),
        'PYTHONDONTWRITEBYTECODE':'1','OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1','MKL_NUM_THREADS':'1',
        'CUDA_VISIBLE_DEVICES':'','NO_PROXY':'127.0.0.1,localhost,::1','no_proxy':'127.0.0.1,localhost,::1'}
    launch=['systemd-run','--user','--quiet','--unit='+unit,'--service-type=exec','--working-directory='+str(out),'--nice=15',
        '-p','MemoryAccounting=yes','-p','MemoryMax='+str(limit),'-p','MemorySwapMax=0','-p','RuntimeMaxSec='+str(deadline+3),
        '-p','KillMode=control-group','-p','TimeoutStopSec=2','-p','SendSIGKILL=yes','-p','OOMPolicy=stop','-p','TasksMax=256',
        '/usr/bin/env','-i']+[k+'='+v for k,v in env.items()]+['/usr/bin/python3','-B',str(ROOT/'guard.py'),str(out/'spec.json')]
    started=time.monotonic();cg='';seen={};samples=[];failure=None
    try:
        response=run(launch);save(out/'launch.json',encoded(response))
        if response['exit_code']:raise RuntimeError('unit_launch_failed')
        state=show(unit);save(out/'initial-unit.json',encoded(state));cg=state['properties']['ControlGroup']
        initial=sample(cg);save(out/'initial-cgroup.json',encoded(initial))
        assert initial['memory.max']==str(limit) and initial['memory.swap.max']=='0'
        assert state['properties']['KillMode']=='control-group'
        while True:
            if case!='monitor_loss':append(monitor,dict(time_unix=time.time()))
            row=sample(cg);row['time_unix']=time.time();row['windows']=latest(host)
            samples.append(row);seen.update(row['processes'])
            events=out/'episode'/'codex_events.jsonl'
            if events.exists():
                for line in events.read_text().splitlines():
                    try:event=json.loads(line)
                    except ValueError:continue
                    item=event.get('item',{})
                    if item and (item.get('type') not in ('mcp_tool_call','agent_message','reasoning','todo_list') or
                        (item.get('type')=='mcp_tool_call' and (item.get('server')!='pyrualean' or item.get('tool') not in ('python','finish')))):
                        failure='forbidden_actual_tool_activity';break
            if failure:break
            if not row['cgroup.procs']:break
            if time.monotonic()-started>deadline+6:failure='outer_deadline';break
            time.sleep(.1)
    finally:
        stop=run(['systemctl','--user','stop',unit]);state=show(unit)
        remaining=sample(cg) if cg else {}
        alive=[]
        for pid,old in seen.items():
            try:
                stat=Path('/proc',pid,'stat').read_text()
                if stat.split()[21]==old['stat'].split()[21]:alive.append(pid)
            except OSError:pass
        ports=[]
        for file,key in [(out/'endpoint.json','port'),(out/'mcp-resource-audit.json','url'),(out/'upstream-endpoint.json','port')]:
            if file.exists():
                value=json.loads(file.read_text())[key]
                port=int(value.split(':')[2].split('/')[0]) if key=='url' else value
                ports.append({'port':port,'closed':closed(port)})
        cleanup=dict(stop=stop,unit=state,cgroup=remaining,observed_pids_alive=alive,ports=ports,
            complete=not alive and not remaining.get('cgroup.procs') and state['properties'].get('MainPID')=='0' and all(p['closed'] for p in ports))
        save(out/'cleanup.json',encoded(cleanup));save(out/'samples.json',encoded(samples))
    result=dict(case=case,cleanup_complete=cleanup['complete'],wall_s=time.monotonic()-started,
        peak_memory_bytes=max([int(s.get('memory.peak') or 0) for s in samples] or [0]),failure=failure,
        windows_min_avail_bytes=min([s['windows']['avail_phys_bytes'] for s in samples] or [0]))
    if case=='hard_limit':result['test_pass']=any('oom_kill 1' in (s.get('memory.events') or '') for s in samples) or state['properties'].get('Result')=='oom-kill'
    if case=='host_loss':result['test_pass']=json.loads((out/'guard-result.json').read_text())['reason']=='host_heartbeat_lost'
    if case=='monitor_loss':result['test_pass']=json.loads((out/'guard-result.json').read_text())['reason']=='monitor_heartbeat_lost'
    save(out/'execution.json',encoded(result));return result

def main():
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--host',type=Path,required=True)
    p.add_argument('--cases',nargs='+',required=True);p.add_argument('--unit-suffix',required=True)
    a=p.parse_args();a.out.mkdir(mode=0o700);os.umask(0o077)
    # Held-open reader verifies append-only Windows publication never needs rename.
    rows=[]
    with a.host.open('rb') as held:
        for i in range(12): rows.append(latest(a.host));time.sleep(.2)
    heartbeat_test=len({r['seq'] for r in rows})>=4 and max(time.time()-r['time_unix'] for r in rows)<5
    save(a.out/'heartbeat-publication-test.json',encoded({'passed':heartbeat_test,'samples':rows,'strategy':'append-only with concurrently held-open Linux reader'}))
    assert heartbeat_test
    plan=dict(fake_only=True,real_provider_calls=0,simulation_boots=0,cases=a.cases,
        builtin_environment='restricted non-paper exact; four auxiliary schemas exposed but calls forbidden',
        allowed_auxiliary_schemas=['list_mcp_resources','list_mcp_resource_templates','read_mcp_resource','request_user_input'],
        native_modules_unchanged=True,substitutions=['host.boot','host.dump_card'],
        binary_sha256=hashlib.sha256(Path(BIN).read_bytes()).hexdigest(),catalog_sha256=hashlib.sha256(CATALOG.read_bytes()).hexdigest(),
        harness={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in ROOT.glob('*.py')})
    plan['native_and_adapter_source_sha256']={str(f.relative_to(REPO)):hashlib.sha256(f.read_bytes()).hexdigest()
        for folder in (REPO/'resources/external/PyRUA-Lean-main/src',REPO/'repro') for f in folder.rglob('*.py')}
    save(a.out/'plan.json',encoded(plan));results=[]
    for case in a.cases:
        host=latest(a.host);admission=[]
        if time.time()-host['time_unix']>2:admission.append('host_heartbeat_not_fresh')
        if host['avail_phys_bytes']<3*2**30:admission.append('Windows_free_below_3GiB')
        if host['avail_pagefile_bytes']<4*2**30:admission.append('Windows_commit_free_below_4GiB')
        available=int(next(l for l in Path('/proc/meminfo').read_text().splitlines() if l.startswith('MemAvailable:')).split()[1])*1024
        if available<2*2**30:admission.append('WSL_available_below_2GiB')
        if admission:
            save(a.out/'admission-blocked.json',encoded({'case':case,'reasons':admission,'windows':host,'wsl_available':available}));break
        result=execute(a.out,case,a.host,a.unit_suffix);results.append(result)
        if not result['cleanup_complete'] or result.get('test_pass') is False:break
    save(a.out/'summary.json',encoded({'results':results,'planned':a.cases,'no_real_provider_or_simulator':True}))
    print(json.dumps({'out':str(a.out),'results':results}))

if __name__=='__main__':main()
