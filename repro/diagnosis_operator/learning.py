"""Frozen acquisition schedules and evidence-based operator shortlists."""
import json

from repro.program_learning.artifacts import read

BRANCHES=('A','B','stack','joint','random')


def schedule(branch):
    if branch not in BRANCHES:raise ValueError('unknown branch')
    if branch=='stack':
        return [dict(evolve=True,active=False,pairs=[i]) for i in (0,1)]+[dict(evolve=False,active=True,pairs=[i]) for i in (2,3)]
    return [dict(evolve=branch in ('B','joint'),active=branch in ('A','joint'),pairs=[2*i,2*i+1]) for i in (0,1)]


def public_feedback(directory,limit=7000):
    """Chronological native tool text only; allocate space across every cell."""
    path=directory/'native_runtime/messages.json'
    if not path.exists():return {'outputs':[],'missing':True}
    texts=[m['content'] for m in read(path) if m.get('role')=='tool']
    allowance=max(1,limit//max(1,len(texts)))
    outputs=[]
    for i,s in enumerate(texts):
        if len(s)>allowance:
            half=max(1,(allowance-40)//2)
            shown=s[:half]+'\n[... middle omitted ...]\n'+s[-half:]
        else:shown=s
        outputs.append({'tool_ordinal':i,'content':shown,'original_characters':len(s),'truncated':len(s)>allowance})
    return {'outputs':outputs,'missing':False,'character_limit':limit}


def pair_value(left,right):
    if not left['valid'] or not right['valid']:return None
    a,b=left['result'],right['result']
    if any(r.get(k) is None for r in (a,b) for k in ('success','env_steps','public_state_queries')):return None
    return (int(b['success'])-int(a['success'])-.005*(b['env_steps']-a['env_steps'])
            -.01*(b['public_state_queries']-a['public_state_queries']))


def shortlist(records,operators,limit=2):
    """Missing program evidence contributes zero, rather than extrapolated gain."""
    scores={}
    for oid in operators:
        rows=[r for r in records if r['operator']==oid and r['value'] is not None]
        if not rows:continue
        means=[sum(r['value'] for r in rows if r['program']==p)/max(1,sum(r['program']==p for r in rows)) for p in range(3)]
        scores[oid]={'program_balanced_gain':sum(means)/3,'valid_pairs':len(rows),
            'program_support':len({r['program'] for r in rows}),
            'repairs':sum(r['outcome']=='01' for r in rows),'regressions':sum(r['outcome']=='10' for r in rows)}
    order=sorted(scores,key=lambda k:(-scores[k]['program_balanced_gain'],scores[k]['regressions'],-scores[k]['program_support'],k))
    return {'selected':order[:limit],'scores':scores,'rule':'mean paired utility gain over three programs; missing program evidence zero; regression/support/lexical tie-break'}


def predicted_choice(models):
    ids=set.intersection(*(set(m['experiments']) for m in models.values()))
    scores={}
    for oid in ids:
        gain=cost=0.
        for model in models.values():
            e=model['experiments'][oid];cost+=e['expected_cost']
            gain+=sum(p*(e['likelihoods'][h]['01']-e['likelihoods'][h]['10']) for h,p in model['prior'].items())
        scores[oid]={'expected_net_success_gain':gain,'expected_paired_steps':cost}
    chosen=min(scores,key=lambda k:(-scores[k]['expected_net_success_gain'],scores[k]['expected_paired_steps'],k)) if scores else None
    return {'selected':chosen,'scores':scores,'scope':'uncalibrated single-trace prediction only; no prospective outcomes or selection data'}
