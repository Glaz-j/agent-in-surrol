"""One real native episode, reachable only with explicit --run and an exact plan digest.

No fake host, backend, card, Robot, toolkit, or MCP replacement exists here.
"""
from __future__ import annotations
import argparse,contextlib,json,os,secrets,signal,socket,subprocess,sys,threading,time
from pathlib import Path
from settings import *
from plan import verify,write_new,file_hash

def process_identity(pid):
    p=Path('/proc')/str(pid)
    return dict(pid=pid,stat=(p/'stat').read_text(),cmdline=(p/'cmdline').read_bytes().decode().split('\0')[:-1],
        pgid=os.getpgid(pid),sid=os.getsid(pid))

def observe_native(out,stopped):
    import httpx
    seen=set()
    while not stopped.wait(.05):
        for p in Path('/proc').glob('[0-9]*'):
            try:
                argv=(p/'cmdline').read_bytes().decode().split('\0')[:-1]
                if not argv or argv[0]!=CODEX or str(out/'episode/workspace') not in argv:continue
                pid=int(p.name)
                if pid in seen:continue
                seen.add(pid);write_new(out/f'codex-process-{pid}.json',process_identity(pid))
                arg=next(x for x in argv if x.startswith('mcp_servers.pyrualean.url='));url=arg.split('=',1)[1].strip('"')
                record={'url':url,'requests':[]}
                with httpx.Client(timeout=3,trust_env=False,headers={'Accept':'application/json, text/event-stream'}) as client:
                    for i,method in enumerate(('initialize','resources/list','resources/templates/list'),1):
                        body={'jsonrpc':'2.0','id':i,'method':method}
                        if method=='initialize':body['params']={'protocolVersion':'2025-03-26','capabilities':{},'clientInfo':{'name':'host-provenance-only','version':'1'}}
                        response=client.post(url,json=body)
                        record['requests'].append({'method':method,'status':response.status_code,'body':response.json()})
                write_new(out/'mcp-capability-observation.json',record)
            except (OSError,ValueError,StopIteration,httpx.HTTPError) as exc:
                if seen and not (out/'observer-error.json').exists():write_new(out/'observer-error.json',{'error_type':type(exc).__name__})

def real_episode(out,guard_port):
    # Imports are deliberately inside the authorized execution boundary.
    from pyrualean.hosts import surrol_native
    from pyrualean.play import play_episode
    if (out/'episode').exists():raise FileExistsError('native_episode_path_already_exists')
    cell=surrol_native.Cell(task='NeedleReach',seed=0).with_budget()
    if cell.max_episode_steps!=50:raise ValueError('native_horizon_mismatch')
    return play_episode(cell,out/'episode',robot='surrol',arm='cells',runtime='codex',model='gpt-6-astra',
        reasoning_effort='high',budget_s=180,max_turns=4,max_attempts=1,codex_bin=CODEX,
        codex_home=str(out/'codex-home'),base_url=f'http://127.0.0.1:{guard_port}/v1',
        api_key_env=CONTRACT['credential_env'],feedback='pure',images='on-demand',guides=False,primitives='full')

def supervised_admission(identity,plan_sha,owner_path,owner_sha):
    out=Path(identity['run_root'])
    if file_hash(owner_path)!=owner_sha:raise ValueError('owner_file_changed')
    binding=json.loads((out/'owner-binding.json').read_text())
    if binding!={'path':str(owner_path),'sha256':owner_sha}:raise ValueError('owner_binding_mismatch')
    if json.loads((out/'claim.json').read_text())['plan_sha256']!=plan_sha:raise ValueError('supervisor_claim_mismatch')
    if json.loads((out/'admission.json').read_text()).get('admitted') is not True:raise ValueError('admission_not_granted')
    permit=json.loads((out/'launch-permit.json').read_text())
    own_cgroup=Path('/proc/self/cgroup').read_text().strip().split(':',2)[2]
    if not own_cgroup.startswith('/user.slice/user-1000.slice/user@1000.service/') or not own_cgroup.endswith('/'+identity['unit_name']):raise ValueError('not_in_owned_cgroup')
    if permit['cgroup']!=own_cgroup or permit['guard_pid']!=os.getppid():raise ValueError('not_launched_by_owned_service_guard')
    if time.monotonic()>=permit['deadline_monotonic'] or file_hash(out/'service-spec.json')!=permit['spec_sha256']:raise ValueError('expired_or_changed_launch_permit')
    for name,path in [('HOME',out/'home'),('XDG_CACHE_HOME',out/'cache')]:
        if os.environ.get(name)!=str(path) or not path.is_dir() or any(path.iterdir()):raise ValueError('not_fresh_private_'+name)
    if os.environ.get('CODEX_HOME') or os.environ.get(CONTRACT['credential_env']):raise ValueError('unexpected_inherited_credential_or_Codex_home')
    for name in ('episode','credentials','codex-home','runner-claim.json'):
        if (out/name).exists():raise FileExistsError('prior_runner_artifact_'+name)

def execute(plan,owner_path,owner_sha):
    owner=json.loads(owner_path.read_text(encoding='utf-8'))
    identity=verify(plan,owner['plan_sha256']);out=Path(identity['run_root']);os.umask(0o077)
    supervised_admission(identity,plan['plan_sha256'],owner_path,owner_sha)
    from supervisor import validate_owner
    validate_owner(identity,owner)
    write_new(out/'runner-claim.json',{'pid':os.getpid(),'plan_sha256':plan['plan_sha256'],'time_unix':time.time(),'fake_stubs':False})
    credential_dir=out/'credentials';credential_dir.mkdir(mode=0o700)
    credential=secrets.token_urlsafe(32);token_file=credential_dir/'bridge.token'
    fd=os.open(token_file,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,'w') as f:f.write(credential)
    # The existing Windows proxy config is not read here. The existing worker reads it only on a real request.
    bridge=None;server=None;thread=None;observer=None;stopped=threading.Event();result={};started=time.monotonic()
    try:
        with socket.socket() as s:
            s.settimeout(.3)
            if s.connect_ex(('127.0.0.1',18318))==0:raise RuntimeError('bridge_port_already_owned')
        command=bridge_command(owner['windows_worker_script'],token_file,out/'bridge-audit')
        with (out/'bridge-stdout.log').open('xb') as stdout,(out/'bridge-stderr.log').open('xb') as stderr:
            bridge=subprocess.Popen(command,stdout=stdout,stderr=stderr,start_new_session=True)
        write_new(out/'bridge-start.json',{'process':process_identity(bridge.pid),'command':command,'source_sha256':file_hash(BRIDGE)})
        deadline=time.monotonic()+10
        while time.monotonic()<deadline:
            if bridge.poll() is not None:raise RuntimeError('bridge_start_failed')
            if b'"status": "listening"' in (out/'bridge-stdout.log').read_bytes():break
            time.sleep(.05)
        else:raise TimeoutError('bridge_start_timeout')
        sys.path.insert(0,str(ROOT/'frozen'))
        from buffered_guard import start
        guard_root=out/'guard';guard_root.mkdir()
        server,thread=start(guard_root,18318,credential,timeout_s=180,attempt_cap=8)
        write_new(out/'guard-endpoint.json',dict(host='127.0.0.1',port=server.server_port,upstream_port=18318,
            guard_source_sha256=file_hash(ROOT/'frozen/buffered_guard.py'),request_deadline_s=180,attempt_cap=8))
        home=out/'codex-home';home.mkdir()
        config=codex_config(server.server_port)
        with (home/'config.toml').open('x') as f:f.write(config)
        write_new(out/'config-binding.json',dict(template_sha256=identity['config_template_sha256'],
            actual_sha256=file_hash(home/'config.toml'),guard_port=server.server_port,only_mcp_server='pyrualean'))
        os.environ[CONTRACT['credential_env']]=credential
        os.environ['PYRUALEAN_CODEX_RETRIES']='0';os.environ['CODEX_AUTO_COMPACT_TOKEN_LIMIT']='945000'
        observer=threading.Thread(target=observe_native,args=(out,stopped),daemon=True);observer.start()
        native=real_episode(out,server.server_port)
        write_new(out/'native-return.json',native)
        result.update(native_returned=True,native_status=native.get('status'),environment_success=native.get('environment_success'))
    except BaseException as exc:
        result.update(error_type=type(exc).__name__)
    finally:
        stopped.set()
        if observer:observer.join(4)
        if server:
            server.shutdown();server.server_close();thread.join(2)
            write_new(out/'guard-state.json',server.state)
        if bridge:
            if bridge.poll() is None:bridge.terminate()
            try:bridge.wait(timeout=8)
            except subprocess.TimeoutExpired:
                with contextlib.suppress(ProcessLookupError):os.killpg(bridge.pid,signal.SIGKILL)
                bridge.wait(timeout=3);result['bridge_fallback_kill']=True
            result['bridge_exit_code']=bridge.returncode
        os.environ.pop(CONTRACT['credential_env'],None)
        result.update(wall_s=time.monotonic()-started,credential_bytes_logged=False)
        write_new(out/'runner-finish.json',result)
    return 0 if result.get('native_returned') else 2

def main():
    p=argparse.ArgumentParser();p.add_argument('--plan',type=Path,required=True);p.add_argument('--owner',type=Path,required=True)
    p.add_argument('--expected-plan-sha256',required=True);p.add_argument('--expected-owner-sha256');p.add_argument('--run',action='store_true');a=p.parse_args()
    plan=json.loads(a.plan.read_text(encoding='utf-8'));verify(plan,a.expected_plan_sha256)
    if not a.run:print(json.dumps({'validated_only':True,'real_api_or_simulation':False}));return 0
    if not a.expected_owner_sha256:p.error('--expected-owner-sha256 is required for a supervised run')
    return execute(plan,a.owner,a.expected_owner_sha256)

if __name__=='__main__':raise SystemExit(main())
