"""Keep matched feedback identical while withholding all outcomes in the control."""
import copy

from repro.program_learning.proposals import request_bytes
from repro.repair.generation import MAX_REQUEST_BYTES
from repro.recovery_feedback_projection.projection import key
from .proposal import BRANCHES, TOOL, system


def payload(projected, branch):
    if branch not in BRANCHES: raise ValueError('unknown synthesis branch')
    original = projected['model_payload']
    if branch != 'unfed_context':
        return copy.deepcopy(original)
    # Build an allowlisted payload rather than deleting only the main outcome
    # array: the comparator scope prose also contains measured success claims.
    return {'source_programs': copy.deepcopy(original['source_programs']),
        'fixed_bodies': copy.deepcopy(original['fixed_bodies']),
        'controller_roles': copy.deepcopy(original['controller_roles']),
        'stronger_fixed_comparator': {
            'role': 'Same fixed regrasp/source programs with the following motion wrapper.',
            'wrapper_python': original['stronger_fixed_comparator']['wrapper_python']},
        'interpretation': 'No execution outcomes, traces, empirical costs, effectiveness summaries or case identifiers are supplied to this branch. Source code, fixed baseline code and API/budget contract are shared. Do not assume unseen outcomes.'}


def request(projected, branch):
    raw=request_bytes([{'role':'system','content':system(branch)},
        {'role':'user','content':key(payload(projected,branch))}],TOOL)
    if len(raw)>MAX_REQUEST_BYTES: raise ValueError('full proposed request exceeds local byte cap')
    return raw
