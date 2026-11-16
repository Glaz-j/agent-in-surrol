"""Bind complete feedback and require all runtime-context parity checks first."""
import copy

from repro.program_learning.artifacts import ROOT, read, sha, seal, verify_seal
from scripts import run_runtime_suffix_preflight as interface
from scripts import run_yield_only_control as ablation

PROJECTED = ROOT/'results/recovery-failure-distribution-v1-20261116/projected-feedback-v1.json'
INTERFACE = ROOT/'runs/recovery-runtime-suffix-preflight-v1-20261116'
INTERFACE_PROOF = ROOT/'results/recovery-runtime-suffix-preflight-v1-20261116/final-audit.json'
ABLATION = ROOT/'runs/recovery-yield-only-v1-20261116'
ABLATION_PROOF = ROOT/'results/recovery-yield-only-v1-20261116/final-audit.json'


def dataset():
    interface.prerequisite()
    ready_manifest = interface.verify(INTERFACE, True)
    ready = verify_seal(read(INTERFACE_PROOF))
    if (not ready['complete_accounting'] or not ready['all_case_parity']
            or len(ready['records']) != 24 or not all(r['qualified'] for r in ready['records'])
            or ready['manifest_sha256'] != ready_manifest['sha256']
            or ready['terminal_sha256'] != sha(INTERFACE/'results.json')
            or ready['auditor_sha256'] != sha(interface.__file__)):
        raise ValueError('all 24 runtime continuation parity checks must pass')
    am = ablation.verify(ABLATION); ap = verify_seal(read(ABLATION_PROOF))
    if (not ap['complete_accounting'] or not ap['comparison_valid']
            or ap['manifest_sha256'] != am['sha256'] or ap['terminal_sha256'] != sha(ABLATION/'results.json')
            or ap['auditor_sha256'] != sha(ablation.__file__) or len(ap['records']) != 48):
        raise ValueError('complete repeat-suppression ablation required')
    for run, proof in ((INTERFACE,ready),(ABLATION,ap)):
        for path, expected in proof['raw_inputs'].items():
            if sha(run/path) != expected: raise ValueError('native prerequisite evidence drift')
    projected = verify_seal(read(PROJECTED))
    for path, expected in projected['implementation'].items():
        if sha(ROOT/path) != expected: raise ValueError('projection implementation drift')
    if (projected['source_feedback_sha256'] != sha(PROJECTED.parent/'complete-feedback.json')
            or projected['primary_audit_sha256'] != sha(PROJECTED.parent/'final-audit.json')
            or projected['progress_audit_sha256'] != sha(interface.PROOF)
            or not projected['verification']['verified_against_all_retained_source_fields']):
        raise ValueError('projected input provenance differs')
    payload = copy.deepcopy(projected['model_payload'])
    rows = {r['case']:r for r in ap['records']}
    if set(rows) != {c['id'] for c in am['cases']}: raise ValueError('ablation case coverage differs')
    payload['repeat_suppression_ablation'] = {
        'change': 'Remove only cached identical-target suppression; keep early yields and all fixed bodies. Complete outcome/cost feedback, no motion details.',
        'columns': ['case_index','success_0_or_1','steps','queries'],
        'all_48_outcomes': [[i,int(rows[c['id']]['success']),rows[c['id']]['steps'],rows[c['id']]['queries']]
            for i,c in enumerate(am['cases'])]}
    dependencies = [PROJECTED, PROJECTED.parent/'complete-feedback.json', PROJECTED.parent/'final-audit.json',
        INTERFACE_PROOF, INTERFACE/'manifest.json', INTERFACE/'results.json',
        ABLATION_PROOF, ABLATION/'manifest.json', ABLATION/'results.json',
        interface.PROOF, interface.SOURCE/'manifest.json', interface.SOURCE/'results.json']
    return seal({'schema':'runtime-suffix-synthesis-feedback-v1','model_payload':payload,
        'dependencies':{p.relative_to(ROOT).as_posix():sha(p) for p in dependencies},
        'inherited_costs': {'distribution':read(PROJECTED.parent/'final-audit.json')['costs'],
            'full_progress':read(interface.PROOF)['costs'],'yield_ablation':ap['costs'],
            'context_interface':ready['costs'],
            'source_generation_refs':['results/recovery-fresh-source-bundles-v1-20261116/source-100.json',
                'results/recovery-fresh-source-bundles-v1-20261116/source-101.json']},
        'scope':'Complete projected original-controller physical evidence plus complete outcome-only strong-comparator and ablation evidence. Runtime interface qualified separately; no new candidate efficacy labels.'})
