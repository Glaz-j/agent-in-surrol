"""Scene-weighted competence values for actual skill-version interventions."""
import math
import numpy as np

from repro.program_learning.artifacts import seal,digest

DIM=10


def fit_router(samples,min_clusters=2):
    if len({s['id'] for s in samples})!=len(samples):raise ValueError('reused version intervention')
    models={};diagnostics={}
    for skill in sorted({s['skill'] for s in samples}):
        for version in sorted({s['version'] for s in samples if s['skill']==skill}):
            rows=[s for s in samples if s['skill']==skill and s['version']==version]
            if any(len(s['features'])!=DIM or not s.get('evidence_sha256') or not s.get('cluster') for s in rows):raise ValueError('incomplete version evidence')
            if type(version) is not int or version<1:raise ValueError('original version is the reference')
            clusters={r['cluster'] for r in rows}
            if len(clusters)<min_clusters:
                diagnostics[f'{skill}/{version}']={'supported':False,'scene_clusters':len(clusters),'samples':len(rows)};continue
            X=np.array([[1.,*r['features']] for r in rows]);y=np.array([r['value'] for r in rows])
            if not np.all(np.isfinite(X)) or not np.all(np.isfinite(y)):raise ValueError('nonfinite version evidence')
            counts={c:sum(r['cluster']==c for r in rows) for c in clusters}
            weights=np.array([1/counts[r['cluster']] for r in rows]);penalty=np.eye(DIM+1);penalty[0,0]=1e-6
            beta=np.linalg.solve(X.T@(weights[:,None]*X)+penalty,X.T@(weights*y))
            models.setdefault(skill,{})[str(version)]={'coefficients':beta.tolist(),
                'lower':X[:,1:].min(axis=0).tolist(),'upper':X[:,1:].max(axis=0).tolist(),
                'margin':.15,'scene_clusters':len(clusters),'samples':len(rows)}
            diagnostics[f'{skill}/{version}']={'supported':True,'scene_clusters':len(clusters),'samples':len(rows),
                'positive_values':int(sum(y>0)),'weighted_mse':float(sum(weights*(X@beta-y)**2)/sum(weights))}
    return seal({'schema':'skill-version-values-v1','models':models,'diagnostics':diagnostics,'samples_sha256':digest(samples),
        'scope':'single skill invocation counterfactuals, extrapolation abstains; no safety guarantee or repeated-intervention independence claim'})


def choose_version(policy,skill,features,index):
    kind=policy['kind']
    if kind=='none':return 0
    if kind=='fixed':return policy['version']
    if kind=='probe':return policy['version'] if index==policy['index'] else 0
    if kind!='learned':raise ValueError('unknown version policy')
    if skill not in policy['models'] or features is None:return 0
    if len(features)!=DIM or any(not math.isfinite(v) for v in features):return 0
    selected=0;best=policy.get('threshold',0.)
    for version,model in sorted(policy['models'][skill].items(),key=lambda item:int(item[0])):
        if not all(a-model['margin']<=x<=b+model['margin'] for x,a,b in zip(features,model['lower'],model['upper'])):continue
        value=model['coefficients'][0]+sum(c*x for c,x in zip(model['coefficients'][1:],features))
        if value>best:selected=int(version);best=value
    return selected


def validate_policy(policy,n_versions):
    if type(n_versions) is not int or not 0<=n_versions<=8:raise ValueError('at most eight retained variants')
    if policy is None:return {'kind':'none'}
    if not isinstance(policy,dict) or policy.get('kind') not in ('none','fixed','probe','learned'):raise ValueError('unknown version policy')
    if policy['kind']=='none':
        if set(policy)!={'kind'}:raise ValueError('none policy fields')
    elif policy['kind'] in ('fixed','probe'):
        expected={'kind','version'}|({'index'} if policy['kind']=='probe' else set())
        if set(policy)!=expected or type(policy['version']) is not int or not 0<=policy['version']<=n_versions:raise ValueError('version range/fields')
        if policy['kind']=='probe' and (type(policy['index']) is not int or policy['index']<0):raise ValueError('probe index')
    else:
        if set(policy)!={'kind','models','threshold'} or not math.isfinite(policy['threshold']):raise ValueError('learned policy fields')
        for skill,versions in policy['models'].items():
            if len(skill)!=64 or any(c not in '0123456789abcdef' for c in skill):raise ValueError('skill key')
            for version,m in versions.items():
                if not version.isdigit() or not 1<=int(version)<=n_versions:raise ValueError('learned version range')
                if len(m['coefficients'])!=DIM+1 or len(m['lower'])!=DIM or len(m['upper'])!=DIM:raise ValueError('competence dimensions')
                if any(not math.isfinite(v) for field in ('coefficients','lower','upper') for v in m[field]):raise ValueError('nonfinite competence')
                if not math.isfinite(m['margin']) or m['margin']<0:raise ValueError('support margin')
                if m['scene_clusters']<2:raise ValueError('insufficient scene support')
    return policy
