"""Model-visible counterexamples exclude the host's perturbation and scene IDs."""
import json
from pathlib import Path

from repro.program_learning.artifacts import read, sha
from repro.monitor_evolution.transport import public_cells


def counterexamples(root, history, *, limit=6, chars_per_episode=10000):
    root = Path(root)
    m = read(root/'manifest.json')
    if not 1 <= limit <= 12 or not 1000 <= chars_per_episode <= 16000:
        raise ValueError('explicit bounded feedback budget required')
    ranked = sorted(history, key=lambda h: (not h['valid'], -(h['score'] or 0), h['candidate']))[:limit]
    result = []
    for h in ranked:
        p = root/h['pair_path']
        if not p.resolve().is_relative_to(root.resolve()) or h['pair_path'].startswith('confirmation/'):
            raise ValueError('only development evidence may drive proposal search')
        if sha(p) != h['pair_sha256']: raise ValueError('counterexample evidence drift')
        record = read(p)
        if record['seed'] != m['development_seed']: raise ValueError('non-development seed in proposal')
        views = {}
        for arm, row in record['rows'].items():
            d = (root/row['result_path']).parent
            if not d.resolve().is_relative_to(root.resolve()): raise ValueError('foreign episode path')
            view = {'native_execution_valid': row['valid'],
                    'native_success': bool(row['valid'] and row['result']['success'])}
            if row['result']:
                view.update(simulation_steps=row['result'].get('env_steps'),
                            state_queries=row['result'].get('public_state_queries'))
            if (d/'program.json').exists(): view['executed_source'] = public_cells(read(d/'program.json'))
            if (d/'native_runtime/messages.json').exists():
                public = [message['content'] for message in read(d/'native_runtime/messages.json')
                          if message.get('role') == 'tool']
                # Keep the earliest and latest public evidence so late success
                # signals do not erase an early failed approach/grasp.
                half = chars_per_episode//2
                joined = '\n'.join(public)
                view['public_feedback'] = joined if len(joined) <= chars_per_episode else joined[:half]+'\n[omitted middle]\n'+joined[-half:]
                view['feedback_truncated'] = len(joined) > chars_per_episode
            views[arm] = view
        result.append({'paired_execution': views, 'monitor_events': record['monitor_events'],
                       'outcome': record['evidence']})
    # Deliberately no history/pair path, task/source ID, seed, candidate ID,
    # intervention parameters, host-only before/after states or test feedback.
    json.dumps(result, allow_nan=False)
    return result
