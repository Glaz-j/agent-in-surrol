"""Exact-body training feedback for a subsequent synthesis step.

This is a prompt builder, not an evaluated joint improvement algorithm. Pilot
loaders require a full study audit, reconstructed now or bound to the exact
published snapshot, including failures. Held-out outcomes never enter a view.
"""
import copy
import json

from repro.program_learning.artifacts import read, sha, digest, verify_seal
from repro.program_learning.proposals import request_bytes
from repro.repair.generation import MAX_REQUEST_BYTES
from repro.monitor_evolution.transport import public_cells
from repro.adaptive_monitor.evidence import alarms
from .compiler import body_digest
from .applicability import validate
from .proposal import SYSTEM, TOOL

REFINEMENT = '''
This is a refinement step with the same frozen base actions, source checkpoints
and 50-step horizon. The native executor permits at most two repair invocations
per episode; a no-op invocation can consume one. Preserve those constraints.
Propose two new distinct bodies, using identifiers absent from used_candidate_ids.
The library and source code in this view were fixed before these training trials.
If supplied, body-specific effects and fitted applicability are training evidence
only. Cases/sites use opaque aliases, with public pre-intervention context shared
across bodies. A fitted model is an empirical single-intervention effect estimate,
not ground truth about repeated deployment. Use physical effects and complete
suffix outcomes to distinguish missing behavior from harmful applicability.
Any changed body needs new paid labels. Do not copy a favorable old body's labels
onto a revision or infer success from a missing/invalid execution. No calibration
or screening outcome is supplied. Never infer that proposed revisions succeeded.
'''


class FeedbackTooLarge(ValueError):
    pass


def metrics(row):
    result = row.get('result') or {}
    return {'valid': row['valid'], 'success': bool(result['success']) if row['valid'] else None,
            'steps': result.get('env_steps'), 'queries': result.get('public_state_queries'),
            'model_tokens': result.get('model_tokens')}


def common_view(objects, sources, api_reference):
    """Outcome-independent inputs, identical for matched/no-new-feedback arms."""
    bodies = objects['bodies']
    return {'schema': 'joint-body-refinement-view-v1', 'api_reference': api_reference,
            'native_horizon': 50, 'max_repair_invocations': 2,
            'source_programs_with_fixed_actions_and_layout': sources,
            'fixed_base_candidate': objects['base'],
            'initial_library': [{'id': b['id'], 'body': b['body'], 'body_sha256': body_digest(b['body'])}
                                for b in bodies],
            'used_candidate_ids': sorted({value for b in bodies for value in (b['id'], b.get('proposal_id', b['id']))}),
            'objective': 'Generate two transferable local recovery behaviors that improve complete downstream outcomes under the unchanged native budget.'}


def training_packet(objects, cases, records, probes):
    """Retain all planned development sites, invalid attempts and exact models.

    The caller must establish native evidence provenance. This pure transform
    additionally checks split membership, body/label/model binding and counts.
    It emits no task identifiers, seed values, candidate selection or held-out
    outcomes. One shared site context avoids duplicating geometry for each body.
    """
    dev = sorted((c for c in cases if c['split'] == 'development'), key=lambda c: c['id'])
    if not dev or len({c['id'] for c in dev}) != len(dev):
        raise ValueError('unique nonempty development cases required')
    aliases = {c['id']: f'case_{i:03d}' for i, c in enumerate(dev)}
    by_case = {c['id']: c for c in dev}
    body_ids = {b['id'] for b in objects['bodies']}
    if set(records) != body_ids or set(probes) != body_ids:
        raise ValueError('complete initial body coverage required')
    sites, evidence = {}, []
    for body in objects['bodies']:
        name, h = body['id'], body_digest(body['body'])
        record = records[name]
        if record['body_sha256'] != h:
            raise ValueError('body record hash differs')
        rows = []
        if record['status'] == 'compilation_rejected':
            if probes[name] or record['model'] is not None or record['native_attempts'] != 0:
                raise ValueError('rejected compilation has unexpected evidence')
            evidence.append({'body_id': name, 'body_sha256': h, 'status': record['status'],
                             'error_type': record['error_type'], 'model': None, 'trials': []})
            continue
        if set(record['controls']) != set(aliases):
            raise ValueError('body controls cross split or omit a development case')
        samples = []
        seen = set()
        for p in probes[name]:
            cid, point, sample = p['case'], p['point'], p['sample']
            if cid not in aliases:
                raise ValueError('non-development evidence in training packet')
            site = aliases[cid]+f'/point_{point["index"]}'
            if site in seen:
                raise ValueError('duplicate body/site trial')
            seen.add(site)
            context = {'source_program': str(by_case[cid]['program']), 'case': aliases[cid],
                       'checkpoint': point['index'], 'pre_intervention': point}
            if site in sites and sites[site] != context:
                raise ValueError('shared site has different pre-intervention state')
            sites[site] = copy.deepcopy(context)
            control = record['controls'][cid]
            if sample is not None:
                if (sample['body_sha256'] != h or sample['action'] != 'check' or sample['probe_monitor'] != 'True'
                        or sample['continuation_policy'] != 'none' or sample['features'] != point['features']
                        or not control['valid'] or not p['row']['valid']
                        or sample['evidence_sha256'] != digest({'control': control['receipt'], 'probe': p['row']['receipt']})):
                    raise ValueError('body-specific paired label contract differs')
                samples.append(sample)
            elif not p['excluded_reason']:
                raise ValueError('unlabelled trial lacks a failure reason')
            rows.append({'site': site, 'control': metrics(control), 'probe': metrics(p['row']),
                         'utility_change': sample['value'] if sample is not None else None,
                         'excluded_reason': p['excluded_reason'], 'interventions': p.get('interventions', [])})
        model = record['model']
        if record['status'] == 'fitted':
            validate(model)
            if (model['body_sha256'] != h or model['samples_sha256'] != digest(samples)
                    or len(samples) != len(probes[name])):
                raise ValueError('fitted model is not bound to all exact-body samples')
        elif record['status'] != 'incomplete_training' or model is not None:
            raise ValueError('unknown fit disposition')
        if (record['retained_samples'] != len(samples) or record['excluded_samples'] != len(probes[name])-len(samples)
                or record['native_attempts'] != len(dev)+len(probes[name])):
            raise ValueError('training counts differ')
        evidence.append({'body_id': name, 'body_sha256': h, 'status': record['status'],
                         'model': copy.deepcopy(model), 'trials': rows})
    return {'sites': sites, 'body_evidence': evidence,
            'scope': 'One unconditional fresh-state intervention followed by the complete unmonitored suffix. All development probes retained; no calibration or screening outcomes.'}


def views(objects, sources, api_reference, cases, records, probes):
    common = common_view(objects, sources, api_reference)
    return {'matched': {**copy.deepcopy(common), 'training_feedback': training_packet(objects, cases, records, probes)},
            'no_new_feedback': copy.deepcopy(common)}


def pack_records(records):
    """Losslessly share repeated field names; retain every row and raw number."""
    def shape(values):
        if values and all(isinstance(v, dict) for v in values) and all(set(v) == set(values[0]) for v in values):
            return {k: shape([v[k] for v in values]) for k in sorted(values[0])}
        return None
    def encode(value, layout):
        return copy.deepcopy(value) if layout is None else [encode(value[k], layout[k]) for k in sorted(layout)]
    layout = shape(records)
    return {'layout': layout, 'rows': [encode(v, layout) for v in records]}


def unpack_records(table):
    def decode(value, layout):
        if layout is None:
            return copy.deepcopy(value)
        if not isinstance(value, list) or len(value) != len(layout):
            raise ValueError('record table has a malformed row')
        return {k: decode(v, layout[k]) for k, v in zip(sorted(layout), value)}
    return [decode(row, table['layout']) for row in table['rows']]


def compact_view(view):
    packed = copy.deepcopy(view)
    if 'training_feedback' not in packed:
        return packed
    feedback = packed['training_feedback']
    sites = feedback.pop('sites')
    feedback['site_table'] = {'keys': list(sites), **pack_records(list(sites.values()))}
    for body in feedback['body_evidence']:
        body['trial_table'] = pack_records(body.pop('trials'))
    feedback['table_encoding'] = ('Each record table has layout and rows. A layout object names fields in alphabetical '
        'order; each row is an array in that order, recursively. A null layout means the value is stored verbatim. '
        'site_table.keys identifies rows in their recorded order. This lossless encoding preserves all sites, '
        'trials, invalid outcomes, costs and numeric precision; no evidence rows are selected or rounded.')
    return packed


def expand_view(view):
    expanded = copy.deepcopy(view)
    if 'training_feedback' not in expanded:
        return expanded
    feedback = expanded['training_feedback']
    table = feedback.pop('site_table')
    rows = unpack_records(table)
    if len(table['keys']) != len(rows) or len(set(table['keys'])) != len(rows):
        raise ValueError('site table key coverage differs')
    feedback['sites'] = dict(zip(table['keys'], rows))
    for body in feedback['body_evidence']:
        body['trials'] = unpack_records(body.pop('trial_table'))
    feedback.pop('table_encoding')
    return expanded


def request(view):
    packed = compact_view(view)
    if expand_view(packed) != view:
        raise ValueError('feedback compaction changed evidence')
    raw = request_bytes([{'role': 'system', 'content': SYSTEM+REFINEMENT},
                         {'role': 'user', 'content': json.dumps(packed, ensure_ascii=False, sort_keys=True, separators=(',', ':'))}], TOOL)
    if len(raw) > MAX_REQUEST_BYTES:
        raise FeedbackTooLarge('full development feedback exceeds request cap; do not silently select favorable cases')
    return raw


def from_pilot(out, audit_path, api_reference):
    """Reconstruct the settled pilot audit before exporting training-only views.

    A fully valid *audit* is required; invalid native attempts may be useful
    feedback and remain explicit. Their presence does not become a passing
    experiment. This function neither selects a candidate nor makes a request.
    """
    from scripts.report_recovery_joint_pilot import audit as reconstruct
    proof = read(audit_path)
    if not proof.get('audit_valid') or proof != reconstruct(out):
        raise ValueError('matching current full pilot audit required')
    return _pilot_views(out, audit_path, api_reference,
                        'Current full pilot audit reconstructed; only development evidence exported. No new model request.')


def _pilot_views(out, audit_path, api_reference, scope):
    """Extract views only after the caller establishes the audit's provenance."""
    m = verify_seal(read(out/'manifest.json'))
    objects = read(out/'objects.json')
    records, probes, sources = {}, {}, {}
    for body in objects['bodies']:
        name = body['id']
        records[name] = read(out/'learning'/name/'record.json')
        probes[name] = read(out/'learning'/name/'probes.json')
        for p in probes[name]:
            directory = (out/p['row']['result_path']).parent
            if p['row']['valid']:
                p['interventions'] = [{k: e.get(k) for k in ('action', 'fired', 'repair_invoked', 'steps')}
                                      for e in alarms(directory)['events']]
            else:
                p['interventions'] = []
    for pid in sorted({c['program'] for c in m['cases'] if c['split'] == 'development'}):
        app = read(out/'applications/development'/objects['bodies'][0]['id']/'none'/f'{pid}.json')
        sources[str(pid)] = public_cells(app['program'])
    result = views(objects, sources, api_reference, m['cases'], records, probes)
    return {'views': result, 'host': {'pilot_manifest_sha256': m['sha256'], 'pilot_audit_sha256': sha(audit_path),
            'pilot_terminal_sha256': sha(out/'results.json'),
            'scope': scope}}


def from_published_pilot(out, audit_path, api_reference):
    """Use the exact published audited snapshot without repeating native replay.

    Every donor file, audit, declared input and repository-owned source must
    match the published commit. Installed third-party dependencies must match
    hashes in that same published pilot manifest. The existing
    from_pilot entry point remains available for a new full reconstruction.
    """
    from repro.program_learning.artifacts import ROOT
    from .publication import verify_published_files, verify_external_dependencies, EXTERNAL_ROOTS
    from scripts.run_recovery_joint_pilot import verify as verify_pilot
    from scripts.report_recovery_joint_pilot import __file__ as auditor_file
    m = verify_pilot(out)
    proof, terminal = read(audit_path), read(out/'results.json')
    if (not proof.get('audit_valid') or proof['manifest_sha256'] != m['sha256']
            or proof['terminal_sha256'] != sha(out/'results.json')
            or proof['auditor_sha256'] != sha(auditor_file)
            or terminal['status'] != 'finished' or terminal['manifest_sha256'] != m['sha256']
            or terminal['budget']['unsettled']):
        raise ValueError('matching completed published pilot audit required')
    files = {p.relative_to(ROOT).as_posix(): sha(p) for p in out.rglob('*')
             if p.is_file() and p.name != '.suite.lock'}
    files[audit_path.relative_to(ROOT).as_posix()] = sha(audit_path)
    for rel, expected in m['external_inputs'].items():
        files[rel] = expected
    def pinned(node):
        if isinstance(node, dict):
            for key, value in node.items():
                if isinstance(value, dict):
                    pinned(value)
                elif (isinstance(value, str) and len(value) == 64 and (ROOT/key).is_file()
                      and (ROOT/key).resolve().is_relative_to(ROOT)):
                    files[key] = value
    pinned(m['implementation'])
    dependencies = {p: h for p, h in files.items() if p.startswith(EXTERNAL_ROOTS)}
    files = {p: h for p, h in files.items() if p not in dependencies}
    source_text = [p for p in files if p.startswith(('repro/', 'scripts/', 'docs/'))
                   and p.endswith(('.py', '.md'))]
    publication = verify_published_files(ROOT, files,
                                         complete_directories=(out.relative_to(ROOT).as_posix(),),
                                         normalized_text_paths=source_text)
    # manifest.json is part of the exact published donor inventory. It binds
    # these installed dependency digests without vendoring third-party assets.
    dependency_receipt = verify_external_dependencies(ROOT, dependencies)
    result = _pilot_views(out, audit_path, api_reference,
        'Published complete study audit and exact donor snapshot verified; only development evidence exported. No new model request.')
    result['host']['publication'] = publication
    result['host']['installed_dependencies'] = dependency_receipt
    return result
