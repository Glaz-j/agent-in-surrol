"""Audit the observed later-stage regrasp without new execution."""
import json
from pathlib import Path
import sys
root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from repro.program_learning.artifacts import read, write_new, sha
from repro.adaptive_monitor.evidence import alarms
from repro.recovery_joint.evidence import paired_label
from repro.recovery_joint.applicability import predict
from scripts.run_recovery_joint_pilot import verify
from scripts.report_monitor_factorial import pair_check

out = root/'runs/recovery-joint-pilot-v1-20261115'
snapshot = root/'results/recovery-joint-pilot-v1-20261115/execution-snapshot-001.json'
proof = read(snapshot)
m = verify(out)
assert proof['snapshot_verified'] and proof['manifest_sha256'] == m['sha256']
audited = {e['path'] for e in proof['episode_rows'] if e['valid']}
case = next(c for c in m['cases'] if c['id'] == 'development-p0-s1732-mixed')
objects = read(out/'objects.json')
findings, paths, prefix = {}, set(), None
for body in objects['bodies']:
    name = body['id']
    record = read(out/'learning'/name/'record.json')
    probe = next(p for p in read(out/'learning'/name/'probes.json') if p['case'] == case['id'] and p['point']['index'] == 2)
    control = record['controls'][case['id']]
    app_path = out/'applications/development'/name/'none/0.json'
    app = read(app_path)
    assert app == read(out/'prepared-fixed'/(name+'__always')/'0.json')
    label, reason = paired_label(out, case, app, body['body'], probe['point'], control, probe['row'])
    assert label == probe['sample'] and reason is None
    for row in (control, probe['row']):
        directory = (out/row['result_path']).parent
        assert directory.relative_to(out).as_posix() in audited and row['valid']
        assert sha(directory/'result.json') == row['receipt']['result_sha256']
        for rel, h in row['result']['evidence_sha256'].items():
            assert sha(directory/rel) == h
        paths.add(directory.relative_to(root).as_posix())
        jp = directory.parent/(directory.name+'-job.json')
        job = read(jp)
        assert job['program'] == app['program']
        paths.add(jp.relative_to(root).as_posix())
        for suffix in ('.claim.json', '.receipt.json'):
            paths.add((out/'budget'/(job['claim']['id']+suffix)).relative_to(root).as_posix())
    physical_prefix = read((out/probe['row']['result_path']).parent/'actions.json')[:probe['point']['step']]
    if prefix is None:
        prefix = physical_prefix
    else:
        assert physical_prefix == prefix
    events = alarms((out/probe['row']['result_path']).parent)['events']
    findings[name] = {'body_sha256': record['body_sha256'], 'control_result': control['result_path'],
        'probe_result': probe['row']['result_path'], 'point': probe['point'], 'sample': label,
        'control_steps': control['result']['env_steps'], 'probe_steps': probe['row']['result']['env_steps'],
        'interventions': [{k: e.get(k) for k in ('fired', 'repair_invoked', 'steps')} for e in events]}
    paths.add(app_path.relative_to(root).as_posix())
earlier = next(p for p in read(out/'learning/fixed_simple/probes.json') if p['case'] == case['id'] and p['point']['index'] == 1)
assert earlier['row']['valid'] and earlier['row']['result']['success']
model_path = out/'learning/generated_1/model.json'
samples_path = out/'learning/generated_1/samples.json'
model = read(model_path)
samples = read(samples_path)
assert not predict(model, findings['generated_1']['point']['features'])['intervene']
result = {'schema': 'joint-regrasp-mechanism-v1', 'mechanism_verified': True,
    'manifest_sha256': m['sha256'], 'native_snapshot_path': snapshot.relative_to(root).as_posix(),
    'native_snapshot_sha256': sha(snapshot), 'case': case, 'checkpoint': 2,
    'exact_common_physical_prefix': True, 'findings': findings,
    'earlier_simple_recovery': {'point': 1, 'result_path': earlier['row']['result_path'],
        'success': True, 'scope': 'The same scene can be rescued earlier by the simple body; this is not a new uniquely solvable task case.'},
    'learned_regrasp': {'model_path': model_path.relative_to(root).as_posix(), 'model_sha256': sha(model_path),
        'samples_path': samples_path.relative_to(root).as_posix(), 'samples_sha256': sha(samples_path),
        'positive_scene_clusters': len({s['cluster'] for s in samples if s['value'] > 0}),
        'prediction_at_site': predict(model, findings['generated_1']['point']['features'])},
    'new_native_attempts': 0, 'new_model_requests': 0,
    'scope': 'Post-hoc mechanism analysis of one exposed development site. Current learned regrasp guard abstains; no held-out or algorithm-level advantage is established.'}
dest = root/'results/recovery-joint-pilot-v1-20261115/regrasp-mechanism-001.json'
if dest.exists():
    assert read(dest) == result, 'stored mechanism analysis differs'
else:
    write_new(dest, result)
paths.update(p.relative_to(root).as_posix() for p in (snapshot, dest, model_path, samples_path))
print(json.dumps({'mechanism_verified': True, 'same_site_successes': {k: v['sample']['probe_success'] for k, v in findings.items()},
                  'regrasp_steps': findings['generated_1']['interventions'][0]['steps'],
                  'total_steps': findings['generated_1']['probe_steps'], 'learned_trigger_enabled': False,
                  'new_native_attempts': 0, 'new_model_requests': 0}))
