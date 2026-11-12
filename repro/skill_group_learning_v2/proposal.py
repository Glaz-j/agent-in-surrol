"""Joint structural candidates with retained, conditionally applicable versions."""
import ast
import re

from repro.program_learning.diagnosis import obj, TEXT
from repro.program_learning.artifacts import digest
from repro.skill_groups.compiler import validate_structure
from repro.skill_group_specialization.compiler import compile_groups
from repro.skill_groups.versions import validate_version

VERSION = obj({'id': TEXT, 'parents': {'type': 'array', 'items': TEXT}, 'scope': {'type': 'string', 'enum': ['psm', 'ecm']},
    'rationale': TEXT, 'failure_boundary': TEXT, 'applicability': TEXT, 'body': TEXT})
STRUCTURE = obj({'cut_expression': TEXT, 'max_statements': {'type': 'integer', 'minimum': 1, 'maximum': 8},
                 'interface_mode': {'type': 'string', 'enum': ['sequence', 'role_set']}})
CANDIDATE = obj({'id': TEXT, 'parents': {'type': 'array', 'items': TEXT}, 'structure': STRUCTURE,
    'versions': {'type': 'array', 'minItems': 2, 'maxItems': 4, 'items': VERSION}, 'rationale': TEXT})
TOOL = {'type': 'function', 'function': {'name': 'submit_group_skill_candidates',
    'description': 'Two different group structures with executable conditionally reusable skill versions.',
    'parameters': obj({'candidates': {'type': 'array', 'minItems': 2, 'maxItems': 2, 'items': CANDIDATE}})}}
SYSTEM = '''You improve native Python robot programs by learning skill boundaries and conditional action versions.
Return exactly two candidate structures, each with two to four retained executable versions.
Use the supplied public robot API, source programs and verified development evidence only.
No task identity, scene seed, hidden simulator state, files, resets, evaluator modifications,
reflection, imports, private attributes, hard-coded scene coordinates or changes to task horizon.

A structure groups straight-line statements while preserving the original statements in place.
cut_expression uses move, grip, observe, release, next_move, next_grip, next_observe,
next_release and length. These are structural booleans and current statement count.
Allowed syntax: finite numerical/bool literals, these names, +,-,*, comparisons,
Boolean operations and conditional expressions. Positive values cut before the next
statement. max_statements is 1..8. Opaque statements remain native barriers.
Groups never cross source cells, control-flow branches or helper scopes. Each loop
iteration/helper invocation creates fresh group memory. Return expressions can be wrapped.
interface_mode sequence exposes the static method sequence; role_set exposes its set.
This descriptor is structural, not a prediction of runtime order or future argument values.
Whole native arguments bind to API roles regardless of source variable/expression spelling.

Each version has scope psm or ecm, applicability expression, and a native Python body.
Body parameters: method (public method name), args (current fully bound role dictionary),
memory (mutable dictionary shared ONLY within this group invocation), features (the
group-entry observation vector), group (structural descriptor), original (callable).
original(values) executes this call's original native method with the supplied role dict.
Return the appropriate native result object, preserving downstream source use. To change
arguments use a local values=dict(args); modify values; then result=original(values).
Do not rebind parameters or session names. Update memory with memory['name']=value.
A false applicability guard runs the unchanged native call. Guards must be pure expressions
over method,args,memory,features,group: literals, arithmetic/comparisons/Boolean logic,
indexing, len/min/max/abs/float/int/bool, and args.get/memory.get/group.get. No robot query
or original() call in a guard. Guards are checked for every action in the selected group.
The body may use the documented public robot API, np/math, ordinary loops and helpers.
No classes, generators, recursive helpers, try/with, dynamic lookup, or argument unpacking.
Finish the body with an explicit return. Do not return a wrapper tuple around the native object.

The runtime selects one retained version at the first action and keeps it for that group.
The version can condition on subsequent current-call arguments and accumulated memory;
it cannot access arguments from source statements that have not yet executed. Public state
queries inside a body are permitted and paid. To inspect changing physical state, query it;
the features argument remains the original group-entry observation, not a fresh measurement.
Group descriptors have scope,interface_mode,methods,roles,action_count,statement_count,
has_grip,has_both,key. Keys are compiler metadata; never branch on key or task-specific IDs.
Features: holding, remaining_fraction, goal_distance, incoming_target_distance,
incoming_height_delta, incoming_closed_gripper, close_command, arm_count, move, grip,
both, group_action_count, group_has_grip, group_has_both, ecm, incoming_step_budget.
Distances use 1 cm times world_scale; arm_count is n_arms/2; group_action_count is capped
count/8; step fractions use the native horizon. Only the incoming declared arm (arm 0
for move_to_both) is observed at entry; other-arm checks require explicit paid queries.

Retain an existing version only with its EXACT existing ID and contents. A revision must
have a new ID and list its parent version IDs. Candidate parent IDs and version parent IDs
are separate namespaces. Avoid variants that only rename code or differ in prose. Aim to
discover versions appropriate for different observable conditions, not a winner per task.
Use real failure/repair dependencies to justify grouping. A group shared across approach,
closure and lift can coordinate evidence through memory; splitting can isolate conflicting
versions. More grouping is not automatically better: reusability, repair locality, code size,
validation cost and old-task regressions will be measured along with native success and cost.
All interventions are complete paid native episodes; no hidden rollback or simulator oracle.
The total response budget is 8192 tokens including reasoning. Keep executable bodies concise.
'''


def executable_signature(candidate):
    return digest({'structure': {**candidate['structure'],
        'cut_expression': ast.dump(ast.parse(candidate['structure']['cut_expression'], mode='eval'), include_attributes=False)},
        'versions': sorted((v['scope'], ast.dump(ast.parse(v['applicability'], mode='eval'), include_attributes=False),
                            ast.dump(ast.parse(v['body']), include_attributes=False)) for v in candidate['versions'])})


def validate_population(value, parents, *, known_candidates=(), known_versions=None):
    known_versions = known_versions or {}
    if type(value) is not dict or set(value) != {'candidates'} or type(value['candidates']) is not list or len(value['candidates']) != 2:
        raise ValueError('two group candidates required')
    candidate_ids, signatures, new_versions = set(), set(), {}
    scopes = {'ecm' if p['task'] in ('ECMReach', 'MisOrient', 'StaticTrack', 'ActiveTrack') else 'psm' for p in parents.values()}
    for c in value['candidates']:
        if type(c) is not dict or set(c) != {'id', 'parents', 'structure', 'versions', 'rationale'}: raise ValueError('group candidate fields')
        if not isinstance(c['id'], str) or re.fullmatch('[a-z][a-z0-9_]{0,39}', c['id']) is None or c['id'] in set(known_candidates) | candidate_ids:
            raise ValueError('new unique candidate id required')
        candidate_ids.add(c['id'])
        if type(c['parents']) is not list or len(set(c['parents'])) != len(c['parents']) or not set(c['parents']) <= set(known_candidates):
            raise ValueError('candidate ancestry differs')
        if not isinstance(c['rationale'], str) or not c['rationale'].strip(): raise ValueError('candidate rationale required')
        validate_structure(c['structure'])
        if type(c['versions']) is not list or not 2 <= len(c['versions']) <= 4: raise ValueError('two to four retained versions')
        local_ids, local_bodies = set(), set()
        for v in c['versions']:
            validate_version(v, known_versions)
            if any(isinstance(n, ast.Constant) and isinstance(n.value, str) and
                   any(prefix in n.value for prefix in ('GROUP_ENTRY', 'GROUP_DISPATCH', 'GROUP_RETURN'))
                   for n in ast.walk(ast.parse(v['body']))):
                raise ValueError('reserved execution evidence labels in version body')
            if any(isinstance(n, ast.Constant) and n.value == 'key' for source in (v['applicability'], v['body']) for n in ast.walk(ast.parse(source))):
                raise ValueError('group hashes are not admissible version features')
            if v['scope'] not in scopes: raise ValueError('version has no supplied native interface')
            if v['id'] in local_ids: raise ValueError('duplicate retained version id')
            local_ids.add(v['id'])
            if v['id'] in known_versions and v != known_versions[v['id']]: raise ValueError('existing version changed in place')
            if v['id'] in new_versions and v != new_versions[v['id']]: raise ValueError('ambiguous new version identity')
            new_versions[v['id']] = v
            body = digest({'scope': v['scope'], 'guard': ast.dump(ast.parse(v['applicability'], mode='eval'), include_attributes=False),
                           'body': ast.dump(ast.parse(v['body']), include_attributes=False)})
            if body in local_bodies: raise ValueError('renamed identical retained behavior')
            local_bodies.add(body)
        signature = executable_signature(c)
        if signature in signatures: raise ValueError('renamed identical joint candidate')
        signatures.add(signature)
        # Validate actual native callback/interface flow, not only standalone ASTs.
        for parent in parents.values():
            scope = 'ecm' if parent['task'] in ('ECMReach', 'MisOrient', 'StaticTrack', 'ActiveTrack') else 'psm'
            for v in c['versions']:
                if v['scope'] == scope:
                    compile_groups(parent, c['structure'], c['versions'], {'kind': 'group_proposal_validation', 'candidate': c['id']},
                                   {'kind': 'fixed', 'version': v['id']})
    return value
