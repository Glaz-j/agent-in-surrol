"""Correct the comparator's treatment of inline public observations.

An empty observation_dependencies list means there is no stored State root;
it does not mean an expression such as robo.state().place_point is unobserved.
Frozen v1 bodies and results remain unchanged.
"""
from .compiler import PARTIAL as V1_PARTIAL

PARTIAL=V1_PARTIAL.replace(" and binding['observation_dependencies']",'')
if PARTIAL==V1_PARTIAL:
    raise ValueError('expected baseline clause missing')
FIXED={'partial':PARTIAL}
