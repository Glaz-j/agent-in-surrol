"""Interleave native source cells and actual runtime interventions.

Only emitted public observations are visible to the selector/model. Physics and
Python stay live in the unchanged native runtime. Extra model requests use the
audited proposer and consume immutable budget slots, including rejected calls.
"""
import ast
import copy
import json
import math
from pathlib import Path

from repro.program_learning.artifacts import write_new,digest,read,sha
from repro.program_learning.proposals import propose,request_bytes
from repro.program_learning.diagnosis import obj,TEXT
from .checkpoints import online_cell

ACTIONS=('continue','check','refresh','repair','model')
ONLINE_TOOL={'type':'function','function':{'name':'submit_online_repair',
    'description':'Submit a local repair function body for the live native Python session.',
    'parameters':obj({'rationale':TEXT,'repair_body':TEXT})}}
ONLINE_SYSTEM='''Repair the robot's CURRENT physical state so the remaining source program can continue.
You receive actual public outputs, a cached state with age, and source code. No reset or replay of the
executed prefix is allowed. Submit one LOCAL Python function BODY; the host will execute it once and
then continue the pending source cells in the SAME Python session. Do not execute the pending program.
Your local variables do not replace the source program's globals. Query robo.state() when needed;
cached coordinates can be stale. Use only np, math, ordinary Python and the public robot API below.
No imports, helper/function/class definitions, global/nonlocal, file/network access, task/seed identity,
private members, or names starting pl_ or ev_. Do not call finish or redefine success. Return may be used
to stop the local repair. All physical actions and queries are charged; keep enough native steps for
the continuation. A post-repair state query is added by the host and is also charged.
PSM API: robo.state(arm=0, step=-1); robo.move_to(xyz, gripper, *, arm=0, target_yaw=None,
target_pitch=None, tol=None, step_clip=None, max_steps=40); robo.set_gripper(close=True, *, arm=0, steps=4);
robo.move_to_both(xyz0,gripper0,xyz1,gripper1,*,target_angle0=None,target_angle1=None,tol=None,step_clip=None,max_steps=40).
robo.n_arms and robo.world_scale are public. xyz is simulator-world units; gripper -1 is closed, +1 open.
State fields: step,steps_left,arm,n_arms,tip_pos,tip_euler,jaw_opening,object_pos,object_yaw,grasp_point,
achieved_goal,desired_goal,goal_dist,holding,success,terminated,truncated,world_scale,place_point,
tip_to_goal,tip_to_achieved. Move fields: reached,final_dist,final_xyz,start_xyz,target_xyz,steps_used,
max_steps,terminated,truncated,angle_reached,angle_error. Gripper fields: steps_used,grasp_constraint,
jaws_blocked,terminated,truncated. Check remaining native budget and stop actions on termination.
'''


def public_cells(program):
    """Remove bookkeeping names from the source view sent to the real model."""
    replacements={'pl_move':'move_to','pl_grip':'set_gripper','pl_both':'move_to_both','pl_observe':'state'}
    class Public(ast.NodeTransformer):
        def visit_Name(self,node):
            if node.id in replacements:
                return ast.copy_location(ast.Attribute(value=ast.Name(id='robo',ctx=ast.Load()),attr=replacements[node.id],ctx=node.ctx),node)
            return node
    result=[]
    for cell in program['candidate']['cells'][1:]:
        tree=ast.parse(cell['code'])
        tree.body=[s for s in tree.body if not (isinstance(s,ast.Expr) and isinstance(s.value,ast.Call) and isinstance(s.value.func,ast.Name) and s.value.func.id=='ev_snapshot')]
        result.append(ast.unparse(ast.fix_missing_locations(Public().visit(tree))))
    return result


def parse_checkpoint(content):
    payload=json.loads(content)
    rows=[json.loads(line[len('EVOLUTION_CHECKPOINT '):]) for line in payload.get('stdout','').splitlines() if line.startswith('EVOLUTION_CHECKPOINT ')]
    if len(rows)!=1:raise ValueError('source cell must emit exactly one checkpoint')
    row=rows[0]
    if set(row)!={'index','step','features','allowed','remaining','arm','last_action','cached_state','last_move'}:
        raise ValueError('checkpoint fields differ')
    if type(row['index']) is not int or type(row['step']) is not int or row['step']<0:
        raise ValueError('invalid checkpoint identity/clock')
    if type(row['allowed']) is not bool or row['remaining']<0:raise ValueError('invalid checkpoint availability')
    if row['allowed'] and (len(row['features'])!=9 or not all(type(x) in (int,float) and math.isfinite(x) for x in row['features'])):
        raise ValueError('invalid public feature vector')
    return row


def select_action(policy,point,used_model_calls):
    """All deployment decisions depend only on emitted public features/budgets."""
    if not point['allowed']:return 'continue','unavailable'
    kind=policy['kind']
    if kind=='none':action='continue'
    elif kind=='probe':action=policy['action'] if point['index']==policy['checkpoint'] else 'continue'
    elif kind=='fixed':action=policy['action']
    elif kind=='threshold':action='check' if not point['features'][0] else 'continue'
    elif kind=='periodic':action='check' if point['index']%2==0 else 'continue'
    elif kind=='direct_replan':
        action='model' if (not point['features'][0] or (point['features'][3] and not point['features'][4])) else 'continue'
    elif kind=='learned':
        values={'continue':0.}
        for a,beta in policy['coefficients'].items():
            if a not in ACTIONS[1:] or len(beta)!=10 or not all(math.isfinite(x) for x in beta):raise ValueError('bad action-value model')
            if a=='refresh' and point['features'][7]<=.5:continue
            if a=='model' and used_model_calls>=policy['max_model_calls']:continue
            values[a]=float(beta[0]+sum(b*x for b,x in zip(beta[1:],point['features'])))
        # A tie keeps execution going; absent action models are not invented.
        action=max(values,key=lambda a:(values[a],a=='continue',-ACTIONS.index(a)))
        if values[action]<=policy.get('threshold',0.):action='continue'
    else:raise ValueError('unknown allocation policy')
    if action not in ACTIONS:raise ValueError('unknown intervention')
    if action=='refresh' and point['features'][7]<=.5:return 'continue','refresh_unavailable_on_single_arm'
    if action=='model' and used_model_calls>=policy['max_model_calls']:return 'continue','episode_model_budget_exhausted'
    return action,'selected'


class BoundaryTransport:
    def __init__(self,program,policy,out,ledger,*,api_key=None,model_timeout_s=75,model_transport=None):
        self.program=program;self.responses=copy.deepcopy(program['responses']);self.policy=copy.deepcopy(policy)
        self.out=Path(out);self.out.mkdir(parents=True,exist_ok=False);self.ledger=ledger
        self.api_key=api_key;self.model_timeout_s=model_timeout_s;self.model_transport=model_transport
        self.consumed=0;self.dispatches=0;self.model_results=[];self.points=[];self.pending=None
        self.last_call=None;self.aborted=False;self.public_program=public_cells(program)
        self.journal=self.out/'dispatch.jsonl';self.journal.open('x',encoding='utf-8').close()

    def exhausted(self):return self.aborted or self.consumed>=len(self.responses)

    def _response(self,message,kind,metadata=None):
        self.dispatches+=1
        with self.journal.open('a',encoding='utf-8') as f:
            f.write(json.dumps({'dispatch':self.dispatches,'kind':kind,'message_sha256':digest(message),'metadata':metadata},sort_keys=True)+'\n')
        calls=message.get('tool_calls',[])
        self.last_call=calls[-1]['id'] if calls else None
        return 200,{'model':'IN_MEMORY_RECORDED_RESPONSES','choices':[{'message':message,'finish_reason':'tool_calls'}],
            'usage':{'prompt_tokens':0,'completion_tokens':0,'total_tokens':0}}

    def _python(self,code,kind,metadata):
        message={'role':'assistant','content':None,'tool_calls':[{'id':f'evolution_{self.dispatches+1}',
            'type':'function','function':{'name':'python','arguments':json.dumps({'code':code})}}]}
        return self._response(message,kind,metadata)

    def _abort(self,reason):
        self.aborted=True;write_new(self.out/'abort.json',{'reason':reason})
        return self._response({'role':'assistant','content':None,'tool_calls':[{'id':'evolution_abort','type':'function',
            'function':{'name':'finish','arguments':json.dumps({'status':'failure','summary':'Runtime intervention or source cell failed.'})}}]},'abort',{'reason':reason})

    def __call__(self,url,body,timeout_s):
        del url
        if self.exhausted():raise RuntimeError('native source sequence exhausted')
        messages=body['messages']
        if self.last_call is not None:
            tools=[m for m in messages if m.get('role')=='tool' and m.get('tool_call_id')==self.last_call]
            if len(tools)!=1:raise ValueError('missing/duplicated native tool feedback')
            payload=json.loads(tools[0]['content'])
            if 'error' in payload:return self._abort('native_python_error')
        if self.pending is not None:
            point=parse_checkpoint(tools[0]['content'])
            expected=self.pending;self.pending=None
            if point['index']!=expected:raise ValueError('checkpoint/source order differs')
            action,reason=select_action(self.policy,point,len(self.model_results))
            decision={'checkpoint':point,'action':action,'reason':reason,'public_feedback_sha256':digest(tools[0])}
            self.points.append(decision);write_new(self.out/'decisions'/f'{point["index"]:03d}.json',decision)
            if action in ('check','refresh','repair'):
                return self._python('ev_intervene('+repr(action)+')','intervention',{'checkpoint':point['index'],'action':action})
            if action=='model':
                public=[m['content'] for m in messages if m.get('role')=='tool' and 'stdout' in json.loads(m['content'])]
                view={'checkpoint':point,'source_program':self.public_program,
                    'continuation_source_cells':self.public_program[max(0,self.consumed-1):],
                    'recent_public_outputs':[s[-6000:] for s in public[-2:]],
                    'feedback_truncated':any(len(s)>6000 for s in public[-2:]) or len(public)>2}
                raw=request_bytes([{'role':'system','content':ONLINE_SYSTEM},{'role':'user','content':json.dumps(view,ensure_ascii=False)}],ONLINE_TOOL)
                dest=self.out/'models'/str(len(self.model_results))
                def validate(value):
                    if type(value) is not dict or set(value)!={'rationale','repair_body'} or not isinstance(value['rationale'],str) or not value['rationale'].strip():raise ValueError('online proposal fields')
                    online_cell(self.program,value['repair_body']);return value
                result=propose(raw,ONLINE_TOOL,dest,self.ledger,validate,api_key=self.api_key,
                    timeout_s=min(timeout_s,self.model_timeout_s),transport=self.model_transport)
                self.model_results.append(result)
                if result['status']=='valid_proposal':
                    cell=online_cell(self.program,read(dest/'submission.json')['repair_body'])
                    write_new(dest/'executable.json',{'code':cell,'submission_sha256':sha(dest/'submission.json')})
                    return self._python(cell,'model_repair',{'checkpoint':point['index'],'proposal_result_sha256':sha(dest/'result.json')})
                # A rejected model request consumes its budget; execute the
                # existing continuation rather than injecting a hand patch.
        message=self.responses[self.consumed];source_index=self.consumed;self.consumed+=1
        calls=message.get('tool_calls',[])
        if len(calls)!=1:raise ValueError('one native call per compiled response required')
        if calls[0]['function']['name']=='python' and source_index>0:self.pending=source_index-1
        return self._response(message,'source',{'source_response_index':source_index})

    def summary(self):
        return {'source_responses_consumed':self.consumed,'source_responses_available':len(self.responses),
            'dispatches':self.dispatches,'aborted':self.aborted,'decisions':len(self.points),
            'model_calls':len(self.model_results),'known_model_tokens':sum(r['tokens']['total_tokens'] for r in self.model_results if r['tokens']),
            'unknown_model_costs':sum(r['tokens'] is None for r in self.model_results),
            'interventions':{a:sum(p['action']==a for p in self.points) for a in ACTIONS}}
