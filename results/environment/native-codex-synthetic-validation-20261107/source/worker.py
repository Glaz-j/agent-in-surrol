"""Full native execution; only host boot/card are replaced with fake data."""
from __future__ import annotations
import argparse, json, os, re, threading, time
from pathlib import Path
import httpx
from wire import start, save, encoded

BIN = '/home/robotics/projects/pyrua-libero-paper-tools/codex-0.155.1/package/bin/codex'
REPO = Path('/mnt/e/so101/project_trials/pyrua-surrol')
CATALOG = REPO / 'resources/external/PyRUA-Lean-main/src/pyrualean/codex-catalog-gpt-6-astra-fallback.json'


def config(port):
    return f'''model="gpt-6-astra"
model_provider="pyrualean"
model_reasoning_effort="high"
model_auto_compact_token_limit=945000
model_catalog_json="{CATALOG}"
approval_policy="never"
project_doc_max_bytes=0
web_search="disabled"
[features]
memories=false
shell_snapshot=false
shell_tool=false
multi_agent=false
apps=false
plugins=false
hooks=false
browser_use=false
computer_use=false
view_image=false
goals=false
api_key_model_discovery=false
enable_request_compression=false
[model_providers.pyrualean]
name="pyrualean"
base_url="http://127.0.0.1:{port}/v1"
wire_api="responses"
env_key="PYRUA_NATIVE_FAKE_CREDENTIAL"
requires_openai_auth=false
supports_websockets=false
request_max_retries=0
stream_max_retries=0
stream_idle_timeout_ms=3000
[mcp_servers.pyrualean]
startup_timeout_sec=10
tool_timeout_sec=40
'''


class FakeBackend:
    _scaling=1
    _task_language='SYNTHETIC fixture; no physical environment exists.'
    _n_arms=1
    _action_mode='yaw'
    def __init__(self, root, case):
        self.root, self.case, self.tip = root, case, [0., 0., 0.]
    def record(self, name, data=None):
        with (self.root/'backend.jsonl').open('a',encoding='utf-8') as f:
            f.write(json.dumps(dict(name=name,data=data,time_unix=time.time()))+'\n')
    def execute_tool(self, name, input_dict):
        self.record(name,input_dict)
        result = None
        if name=='move_to':
            if self.case=='hung_tool':
                save(self.root/'hung-entered.json',encoded({'location':'fake_move_to'}))
                threading.Event().wait(600)
            old=self.tip; self.tip=list(input_dict['xyz'])
            result=dict(start_xyz=old,final_xyz=self.tip,target_xyz=self.tip,final_dist=0.,
                reached=True,steps_used=0,max_steps=1,terminated=False,truncated=False,
                final_angle=0.,angle_error=0.,angle_reached=True,rot_kind='yaw')
        elif name!='view_env_state': raise RuntimeError('Unexpected fake primitive: '+name)
        envelope=dict(step=0,terminated=False,truncated=False,state=dict(step=0,steps_left=50,
            tip_pos=self.tip,tip_euler=[0.,0.,0.],jaw_opening=1.,desired_goal=[1.,1.,1.],
            achieved_goal=self.tip,goal_dist=1.,holding=False,success=False,n_arms=1))
        if result is not None: envelope['log']={'result':result}
        return envelope
    def solved(self): return False
    def env_steps(self): return 0
    def artifact(self,*args,**kwargs): raise RuntimeError('Fake has no images')
    def cancel(self,*args,**kwargs): self.record('cancel')
    def close(self): self.record('close')
    def conclude(self): self.record('conclude')


def observe(root, stopped):
    """Read-only observation of actual native argv and absent MCP resource surface."""
    seen=set()
    while not stopped.is_set():
        for proc in Path('/proc').glob('[0-9]*'):
            try:
                argv=(proc/'cmdline').read_bytes().decode().split('\0')[:-1]
                if not argv or argv[0]!=BIN or str(root/'episode'/'workspace') not in argv or not any('mcp_servers.pyrualean.url=' in a for a in argv): continue
                pid=int(proc.name)
                if pid in seen: continue
                seen.add(pid)
                save(root/f'codex-process-{pid}.json',encoded(dict(pid=pid,argv=argv,
                    pgid=os.getpgid(pid),sid=os.getsid(pid),stat=(proc/'stat').read_text())))
                arg=next(a for a in argv if a.startswith('mcp_servers.pyrualean.url='))
                url=arg.split('=',1)[1].strip('"')
                audit={'url':url,'requests':[]}
                with httpx.Client(timeout=3,trust_env=False,headers={'Accept':'application/json, text/event-stream'}) as c:
                    for i,method in enumerate(['initialize','resources/list','resources/templates/list'],1):
                        body={'jsonrpc':'2.0','id':i,'method':method}
                        if method=='initialize': body['params']={'protocolVersion':'2025-03-26','capabilities':{},'clientInfo':{'name':'fixture-resource-audit','version':'1'}}
                        response=c.post(url,json=body)
                        audit['requests'].append({'method':method,'status':response.status_code,'body':response.json()})
                save(root/'mcp-resource-audit.json',encoded(audit))
            except (OSError,ValueError,httpx.HTTPError,StopIteration) as exc:
                if 'pid' in locals() and pid in seen and not (root/'observer-error.json').exists():
                    save(root/'observer-error.json',encoded({'error':type(exc).__name__}))
        stopped.wait(.02)


def main():
    p=argparse.ArgumentParser(); p.add_argument('--out',type=Path,required=True); p.add_argument('--case',required=True)
    a=p.parse_args(); root=a.out
    os.umask(0o077)
    server,thread=start(root,a.case)
    save(root/'endpoint.json',encoded({'port':server.server_port,'host':'127.0.0.1','forwarding':False}))
    home=root/'codex-home';home.mkdir(); save(home/'config.toml',config(server.server_port).encode())
    os.environ['CODEX_HOME']=str(home);os.environ['PYRUA_NATIVE_FAKE_CREDENTIAL']='FAKE_ONLY_NOT_A_REAL_CREDENTIAL'
    os.environ['PYRUALEAN_CODEX_RETRIES']='0';os.environ['CODEX_AUTO_COMPACT_TOKEN_LIMIT']='945000'
    from pyrualean.hosts import surrol_native as host
    from pyrualean.prompt import TaskCard
    from pyrualean.play import play_episode
    import pybullet
    def forbidden(*args,**kwargs):
        with (root/'forbidden-simulation.jsonl').open('a') as f: f.write('{}\n')
        raise AssertionError('Simulation is forbidden in this fixture')
    for name in ('connect','resetSimulation','stepSimulation','loadURDF','loadSDF','loadMJCF'):
        setattr(pybullet,name,forbidden)
    host.SurrolBackend.__init__=forbidden;host.EcmBackend.__init__=forbidden
    backend=FakeBackend(root,a.case)
    def boot(*args,**kwargs):
        host.adapt_image_note(())
        return backend,[]
    def card(*args,**kwargs):
        value=TaskCard(suite='surrol',task='NeedleReach',seed=0,task_language=backend._task_language,
            object_names=[],max_env_steps=50,robot='surrol')
        save(root/'synthetic-task-card.json',value.to_json().encode())
        return value
    host.boot=boot;host.dump_card=card
    stopped=threading.Event();observer=threading.Thread(target=observe,args=(root,stopped),daemon=True);observer.start()
    try:
        result=play_episode(host.Cell(task='NeedleReach',seed=0).with_budget(),root/'episode',
            robot='surrol',arm='cells',runtime='codex',model='gpt-6-astra',reasoning_effort='high',
            codex_bin=BIN,codex_home=str(home),base_url=f'http://127.0.0.1:{server.server_port}/v1',
            api_key_env='PYRUA_NATIVE_FAKE_CREDENTIAL',budget_s=30,max_turns=2,max_attempts=1,
            images='on-demand',feedback='pure',guides=False,primitives='full')
        save(root/'native-return.json',encoded(result))
    finally:
        stopped.set();observer.join(4);server.shutdown();server.server_close();thread.join(2)
        save(root/'wire-state.json',encoded(server.state))
        save(root/'worker-complete.json',encoded(dict(fake_backend=True,real_provider_calls=0,simulation_steps=0,
            simulation_attempts=int((root/'forbidden-simulation.jsonl').exists()))))


if __name__=='__main__': main()
