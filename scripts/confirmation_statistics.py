"""Predeclared paired statistics, independent of observed confirmation outcomes."""
import math
import numpy as np


def exact_discordance(gains, regressions):
    """Two-sided exact McNemar/binomial test, conditional on discordant pairs."""
    if type(gains) is not int or type(regressions) is not int or min(gains,regressions)<0:
        raise ValueError("discordant counts must be nonnegative integers")
    n=gains+regressions
    if not n:
        return 1.0
    return min(1.0,2*sum(math.comb(n,i) for i in range(min(gains,regressions)+1))/2**n)


def holm(pvalues):
    if any(not 0<=p<=1 for p in pvalues):
        raise ValueError("p-values must be in [0,1]")
    adjusted=[None]*len(pvalues)
    largest=0.
    for rank,index in enumerate(sorted(range(len(pvalues)),key=lambda i:pvalues[i])):
        largest=max(largest,min(1.,(len(pvalues)-rank)*pvalues[index]))
        adjusted[index]=largest
    return adjusted


def paired_bootstrap(groups, *, replicates=10000, seed=20261112):
    """Equal-task mean paired difference, resampling paired scenes within each task.

    groups maps task names to (reference, candidate) pairs. For success use all
    declared scenes as 0/1 pairs. For step differences use only shared successes
    and explicitly report excluded tasks and the resulting conditional estimand.
    """
    usable={k:np.asarray(v,dtype=float) for k,v in groups.items() if len(v)}
    if not usable:
        return {"estimate":None,"ci95":None,"tasks":0,"pairs":0,"replicates":replicates,"seed":seed}
    if any(a.ndim!=2 or a.shape[1]!=2 or not np.isfinite(a).all() for a in usable.values()):
        raise ValueError("finite paired observations required")
    rng=np.random.default_rng(seed)
    draws=np.zeros(replicates)
    estimate=0.
    for task in sorted(usable):
        a=usable[task]
        delta=a[:,1]-a[:,0]
        estimate+=float(delta.mean())
        indices=rng.integers(0,len(delta),size=(replicates,len(delta)))
        draws+=delta[indices].mean(axis=1)
    draws/=len(usable)
    estimate/=len(usable)
    return {"estimate":estimate,"ci95":[float(x) for x in np.quantile(draws,[.025,.975])],
            "tasks":len(usable),"pairs":sum(len(a) for a in usable.values()),
            "replicates":replicates,"seed":seed,"numpy_version":np.__version__,
            "estimand":"equal-task candidate-minus-reference mean; paired scene resampling within task"}
