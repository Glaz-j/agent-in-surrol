"""Astra proposes operators; fixed-budget physics, not prose, selects them."""
from .edits import validate_operator
from repro.program_learning.diagnosis import obj,TEXT
from repro.program_learning.artifacts import digest

RULE=obj({'before':TEXT,'after':TEXT,'selection':{'type':'string','enum':['first','last','all']},
    'capture_types':{'type':'object','additionalProperties':{'type':'string','enum':['expression','pure_expression','number','name']}}})
OPERATOR=obj({'id':TEXT,'origin':{'type':'string','enum':['induction','mutation','merge']},
    'parents':{'type':'array','items':{'type':'string'}},'rationale':TEXT,'failure_boundary':TEXT,
    'rules':{'type':'array','minItems':1,'maxItems':4,'items':RULE}})
TOOL={'type':'function','function':{'name':'submit_operators','description':'Submit three executable structural repair operators.',
    'parameters':obj({'operators':{'type':'array','minItems':3,'maxItems':3,'items':OPERATOR}})}}

SYSTEM='''Learn executable structural repair operators from the supplied verified before/after programs.
You are proposing code transformations, not whole replacement programs and not task-specific policies.
Every rule is two Python CALL EXPRESSIONS, before and after, with the same literal public robo method.
Allowed methods: move_to, move_to_both, set_gripper, home, roll_to, roll_by, cvc, track.
Names beginning CAP_ in before are metavariables matching AST expressions. Repeated roles must match exactly.
after may use only those bound CAP_ roles and standard predefined names robo, np, math, min, max, int, etc.
Specify a capture_types predicate for every CAP_ role: number (finite numeric literal), name (variable),
pure_expression (no calls or assignments), or expression (any expression). No unbound local variables.
Positional arguments match exactly; before keyword arguments match a subset, independent of order.
Unmentioned keyword arguments are preserved by the compiler, not dropped. after must retain all matched
keyword names and may add others. Do not replace a public robot method with a different one.
selection chooses first, last or all lexical matching call sites across Python cells. This is lexical order,
NOT dynamic execution order. Helper/loop call sites may execute repeatedly. Rules apply in listed order.
Runtime applicability checks can be expressed using conditional expressions inside after; every robo.state()
query is real and charged. The full program must pass the existing native candidate checker and sandbox.
Do not inspect task identity, scene IDs, seed values, files, hidden simulator fields, or reset the environment.
Do not insert trace coordinates. Use captured program roles or live public state. The native horizon remains
unchanged. Outcome is the simulator predicate, never the finish text. Geometry and nonmatching code remain
unchanged by this grammar. Do not claim that AST matching guarantees physical applicability.
Return three meaningfully distinct operators, each with 1-4 rules, rationale and an explicit failure boundary.
At round 0 all origins are induction with empty parents. At round 1 return two mutations (one parent each)
and one merge (at least two parents), using IDs of prior operators. The feedback includes every candidate's
development score and selected public counterexamples; improve or simplify using that evidence.
This is a bounded research pilot. Favor transferable, local changes and lower regression risk, not complexity.
'''


def validate_population(value,parents=(),round_index=0):
    if type(value) is not dict or set(value)!={'operators'} or len(value['operators'])!=3:
        raise ValueError('three operators required')
    ops=value['operators']
    if len({o['id'] for o in ops})!=3 or set(o['id'] for o in ops)&set(parents):raise ValueError('duplicate operator id')
    for op in ops:validate_operator(op,parents)
    if round_index==0 and any(o['origin']!='induction' for o in ops):raise ValueError('initial population must be inducted')
    if round_index==1 and sorted(o['origin'] for o in ops)!=['merge','mutation','mutation']:raise ValueError('two mutations and one merge required')
    if len({digest(o['rules']) for o in ops})!=3:raise ValueError('duplicate rewrite content')
    return value
