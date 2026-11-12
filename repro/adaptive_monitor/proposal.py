"""A common search object includes executable behavior and observation placement."""
import copy

from repro.program_learning.diagnosis import obj, TEXT
from repro.program_learning.artifacts import digest
from repro.monitor_factorial.proposal import SYSTEM as PAIR_SYSTEM
from repro.monitor_evolution.proposal import TOOL as PAIR_TOOL
from repro.monitor_learning.compiler import validate_pair
from repro.boundary_learning.compiler import validate_rule, compile_layout

LAYOUT = obj({'priority_expression': TEXT, 'max_new_boundaries': {'type': 'integer', 'minimum': 0, 'maximum': 12}})
PAIR = copy.deepcopy(PAIR_TOOL['function']['parameters']['properties']['pairs']['items'])
TOOL = {'type': 'function', 'function': {'name': 'submit_program_monitor_layouts',
        'description': 'Submit two distinct jointly designed action, monitor, repair and checkpoint candidates.',
        'parameters': obj({'candidates': {'type': 'array', 'minItems': 2, 'maxItems': 2,
                         'items': obj({'pair': PAIR, 'layout': LAYOUT})}})}}
SYSTEM = PAIR_SYSTEM + '''
This study extends the search object: each candidate contains pair plus layout.
The pair follows the preceding executable contract. Its layout additionally places
checkpoints BETWEEN top-level statements in source cells; original cell endings remain.
The priority_expression uses only move, grip, observe, both, release, compound,
next_move, next_grip, next_observe, next_release, next_compound, position and room.
These describe the statement to the LEFT of a cut and its immediate successor.
position is relative position within that cell; room is remaining native cell capacity
divided by 16. Allowed expressions: finite numeric/bool literals, these names,
addition/subtraction/multiplication, comparisons, Boolean logic and conditional expressions.
No calls, attributes, indexing, division, exponentiation or other names. Positive priorities
rank candidate cuts, with source order breaking ties, subject to max_new_boundaries (0..12).
One native cell is reserved for online local repair. No cuts inside loops or helper bodies.
An outer compound statement can be followed by a cut; that cut does not inspect its interior.
Changing layout cannot reorder or modify the original statements. Moving a check changes
which last public action and cached state are available and how much budget remains.
The same structural rule transfers to all supplied programs. Never identify a source by
task name, seed, scenario, literal coordinate or an external case label.

Use the paired, actually executed counterexamples to decide whether to alter action
parameters, monitor conditions, local repair or checkpoint placement. A successful
unmonitored control does not by itself make every alarm false. Missing monitor output
at legal termination is unknown; do not treat it as absence of an alarm. A repair may
prevent one failure while exhausting the continuation budget. Evidence also includes
successful trials and costs. No success claims based solely on your generated code.
Candidates may share action/monitor behavior when testing different layouts; the full
executable candidate (including layout) must differ. Keep pair identifiers unique.
'''


def validate_population(value, used_ids=()):
    if (type(value) is not dict or set(value) != {'candidates'}
            or type(value['candidates']) is not list or len(value['candidates']) != 2):
        raise ValueError('exactly two joint candidates required')
    ids = []
    signatures = []
    for candidate in value['candidates']:
        if type(candidate) is not dict or set(candidate) != {'pair', 'layout'}:
            raise ValueError('pair and layout required')
        validate_pair(candidate['pair'])
        validate_rule(candidate['layout'])
        ids.append(candidate['pair']['id'])
        signatures.append(digest({'pair': {k: candidate['pair'][k]
                          for k in ('policy_rules', 'monitor_expression', 'repair_body')}, 'layout': candidate['layout']}))
    if len(set(ids)) != 2 or set(ids) & set(used_ids): raise ValueError('candidate ids reused')
    if len(set(signatures)) != 2: raise ValueError('identical executable joint candidates')
    return value


def compile_candidate(parent, candidate, ref):
    return compile_layout(parent, candidate['pair'], candidate['layout'], ref)
