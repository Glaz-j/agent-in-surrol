"""Read-only observation-dependency inventory for three exposed training programs.

This is a syntactic feasibility diagnostic, not a stale-state detector. It never
executes source code, reads rollout labels, or changes a running experiment.
"""
import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from repro.program_learning.analysis import analyze
from repro.program_learning.artifacts import read, sha, seal, verify_seal, write_new

PARENTS = ROOT / 'runs/recovery-policy-learning-v1-20261116/parents'
SOURCES = ('repro/program_learning/analysis.py', 'repro/recovery_joint/compiler.py',
           'repro/monitor_learning/compiler.py', 'repro/adaptive_monitor/scenarios.py',
           'repro/adaptive_monitor/episode.py', 'repro/efficiency/scenarios.py')


def inventory(responses):
    graph = analyze(responses)
    nodes = graph['nodes']
    incoming = {node['id']: [] for node in nodes}
    for edge in graph['edges']:
        if edge['kind'] == 'read_after_write':
            incoming[edge['consumer']].append(edge['producer'])
    result = []
    for node in nodes:
        calls = [call for call in node['calls'] if call['kind'] == 'actuate']
        if not calls:
            continue
        seen, stack = set(), list(incoming[node['id']])
        while stack:
            current = stack.pop()
            if current in seen:
                continue
            seen.add(current)
            stack.extend(incoming[current])
        observations = []
        for index in sorted(seen):
            origin = nodes[index]
            if not any(call['kind'] == 'observe' for call in origin['calls']):
                continue
            between = [other['id'] for other in nodes[index+1:node['id']]
                       if any(call['kind'] == 'actuate' for call in other['calls'])]
            observations.append({'observation_statement': index,
                                 'intervening_action_statements': between})
        result.append({'statement': node['id'], 'calls': calls,
                       'read_dependency_ancestors': sorted(seen),
                       'observation_dependencies': observations,
                       'opaque_or_compound_in_slice': any(nodes[i]['opaque'] or nodes[i]['compound']
                                                          for i in seen | {node['id']})})
    return {'graph': graph, 'action_dependencies': result,
            'action_statements': len(result),
            'action_statements_with_prior_observation_dependencies': sum(bool(r['observation_dependencies']) for r in result),
            'action_statements_with_intervening_actions': sum(any(o['intervening_action_statements']
                for o in r['observation_dependencies']) for r in result)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    destination = args.out.resolve()
    if not destination.is_relative_to(ROOT / 'results'):
        raise ValueError('report must be within repository results')
    reports = []
    for index in range(3):
        path = PARENTS / f'{index}.json'
        parent = verify_seal(read(path))
        reports.append({'parent_path': path.relative_to(ROOT).as_posix(),
                        'parent_file_sha256': sha(path), 'parent_sha256': parent['sha256'],
                        'task_for_reporting_only': parent['task'],
                        'inventory': inventory(parent['responses'])})
    record = seal({'schema': 'recovery-program-context-inventory-v1',
                   'implementation': {p: sha(ROOT / p) for p in SOURCES +
                                      ('scripts/inspect_recovery_program_context.py',)},
                   'programs': reports,
                   'costs': {'native_attempts': 0, 'model_calls': 0},
                   'scope': 'Only three already exposed training programs; no held-out programs or scene labels.',
                   'limitations': ['Dependencies are syntactic may-dependencies, not proven stale values or physical causes.',
                                   'Actions are counted by source statement, not dynamic invocation or environment step.',
                                   'Compound and opaque statements remain atomic; data dependencies are not a complete alias analysis.',
                                   'An intervening action does not imply the observation became invalid.',
                                   'No controller, source mutation, dynamic perturbation or transfer improvement is evaluated.']})
    write_new(destination, record)
    for row in reports:
        inv = row['inventory']
        print(row['task_for_reporting_only'], {k: inv[k] for k in (
            'action_statements', 'action_statements_with_prior_observation_dependencies',
            'action_statements_with_intervening_actions')})


if __name__ == '__main__':
    main()
