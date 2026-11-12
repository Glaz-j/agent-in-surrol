"""Cost-sensitive Bayesian experiment design over explicit noisy predictions.

Predictions must be supplied by a separate, provenance-bound hypothesis model.
This module never invents likelihoods from the observed outcome. A mathematical
posterior is conditional on that model, not proof of physical causation.
"""
from __future__ import annotations

import copy
import math

from .artifacts import digest


def distribution(p):
    if (not isinstance(p,dict) or not p or any(not isinstance(k,str) for k in p)
            or any(type(v) not in (float,int) or not math.isfinite(v) or v<0 for v in p.values())
            or not math.isclose(sum(p.values()),1.,rel_tol=0,abs_tol=1e-9)):
        raise ValueError('finite normalized categorical distribution required')
    return p


def entropy(p):
    return -sum(v*math.log(v) for v in p.values() if v>0)


class ActiveDiagnosis:
    def __init__(self,model):
        if model.get('schema')!='intervention-hypotheses-v1' or not model.get('prediction_provenance'):
            raise ValueError('explicit prediction model provenance required')
        self.model=copy.deepcopy(model)
        self.posterior=dict(distribution(model['prior']))
        self.history=[];self.clusters=set();self.attempt_ids=set()
        self.model_sha256=digest(model)
        hs=set(self.posterior)
        if not model['experiments']:raise ValueError('no experiments')
        for e in model['experiments'].values():
            if (type(e['expected_cost']) not in (int,float) or not math.isfinite(e['expected_cost'])
                    or e['expected_cost']<=0 or set(e['likelihoods'])!=hs):
                raise ValueError('invalid experiment cost or hypothesis coverage')
            outcomes=None
            for p in e['likelihoods'].values():
                distribution(p)
                outcomes=set(p) if outcomes is None else outcomes
                if set(p)!=outcomes:raise ValueError('different outcome alphabets')

    def information_gain(self,experiment):
        likelihoods=self.model['experiments'][experiment]['likelihoods']
        outcomes=next(iter(likelihoods.values()))
        expected_entropy=0.
        for outcome in outcomes:
            mass=sum(prior*likelihoods[h][outcome] for h,prior in self.posterior.items())
            if mass:
                post={h:prior*likelihoods[h][outcome]/mass for h,prior in self.posterior.items()}
                expected_entropy+=mass*entropy(post)
        return max(0.,entropy(self.posterior)-expected_entropy)

    def choose(self,remaining_cost,*,minimum_gain=1e-8):
        if not math.isfinite(remaining_cost) or remaining_cost<0:
            raise ValueError('remaining budget must be nonnegative')
        scores=[]
        for name,e in self.model['experiments'].items():
            gain=self.information_gain(name)
            if e['expected_cost']<=remaining_cost and gain>minimum_gain:
                scores.append({'experiment':name,'expected_information_gain':gain,
                    'expected_cost':e['expected_cost'],'score':gain/e['expected_cost']})
        selected=min(scores,key=lambda r:(-r['score'],r['experiment'])) if scores else None
        return {'selected':selected,'candidates':sorted(scores,key=lambda r:r['experiment']),
            'posterior_before':dict(self.posterior),'prediction_model_sha256':self.model_sha256,
            'reason':'information_per_cost' if selected else 'budget_or_no_discriminating_experiment'}

    def observe(self,experiment,outcome,*,pair_cluster,attempt_ids,evidence_sha256):
        # Two variants of one initial scene form ONE paired observation. The
        # same scene cluster cannot be treated as fresh independent evidence.
        ids=tuple(attempt_ids)
        if not pair_cluster or pair_cluster in self.clusters or len(ids)!=2 or len(set(ids))!=2 or self.attempt_ids.intersection(ids):
            raise ValueError('duplicate/dependent pair or missing two physical attempts')
        if len(evidence_sha256)!=64 or any(c not in '0123456789abcdef' for c in evidence_sha256):
            raise ValueError('paired evidence digest required')
        likelihoods=self.model['experiments'][experiment]['likelihoods']
        if outcome not in next(iter(likelihoods.values())):raise ValueError('unknown outcome')
        weights={h:p*likelihoods[h][outcome] for h,p in self.posterior.items()}
        mass=sum(weights.values())
        before=dict(self.posterior)
        # A zero-likelihood observation falsifies the whole prediction model.
        # Do not silently smooth it into a confident attribution.
        if mass<=0:
            raise ValueError('observation falsifies prediction model; explicit model revision needed')
        self.posterior={h:w/mass for h,w in weights.items()}
        self.clusters.add(pair_cluster);self.attempt_ids.update(ids)
        record={'experiment':experiment,'outcome':outcome,'pair_cluster':pair_cluster,
            'attempt_ids':list(ids),'evidence_sha256':evidence_sha256,
            'posterior_before':before,'posterior_after':dict(self.posterior),
            'predictive_probability':mass,'prediction_model_sha256':self.model_sha256}
        self.history.append(record)
        return copy.deepcopy(record)

    def stopping(self,*,min_pairs=2,posterior_threshold=.95):
        if type(min_pairs) is not int or min_pairs<1 or not .5<posterior_threshold<=1:
            raise ValueError('invalid frozen stopping rule')
        winner=max(self.posterior,key=self.posterior.get)
        return {'stop':len(self.history)>=min_pairs and self.posterior[winner]>=posterior_threshold,
                'hypothesis':winner,'posterior':self.posterior[winner],
                'independent_pairs':len(self.history),
                'scope':'conditional attribution under the supplied likelihood model'}
