"""Read-only plan preparation. It never imports the simulator or reads credential/config bytes."""
from __future__ import annotations
import argparse,hashlib,importlib.metadata,importlib.util,json,os,platform,re,sys
from pathlib import Path
from settings import *

def digest_bytes(data):return hashlib.sha256(data).hexdigest()
def digest(value):return digest_bytes(json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode())
def file_hash(path):return digest_bytes(Path(path).read_bytes())
def write_new(path,value):
    with Path(path).open('x',encoding='utf-8') as f:json.dump(value,f,indent=2,ensure_ascii=False)

def implementation():
    paths=list(ROOT.glob('*.py'))+list((ROOT/'frozen').glob('*.py'))
    return {p.relative_to(ROOT).as_posix():file_hash(p) for p in sorted(paths)}

def source_identity():
    paths=set()
    for directory in [REPO/'resources/external/PyRUA-Lean-main/src',REPO/'repro']:
        for p in directory.rglob('*'):
            if p.is_file() and p.suffix in ('.py','.md','.json') and '__pycache__' not in p.parts:paths.add(p)
    paths.add(BRIDGE)
    return {str(p.relative_to(REPO)):file_hash(p) for p in sorted(paths)}

def environment():
    names=('numpy','gym','pybullet','mcp','httpx','uvicorn','scipy','Pillow')
    versions={}
    for name in names:
        try:versions[name]=importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:versions[name]=None
    return dict(python_executable=sys.executable,python_version=platform.python_version(),packages=versions)

def surrol_identity():
    # The frozen adapter __init__ adds this namespace-package root at runtime.
    # Preparation hashes it directly, without importing adapter or simulator code.
    root=REPO/'resources/official_code/SurRoL/surrol'
    if not root.is_dir():raise ValueError('SurRoL_source_directory_missing')
    files={str(p.relative_to(root)):file_hash(p) for p in sorted(root.rglob('*')) if p.is_file() and '__pycache__' not in p.parts
        and (p.suffix=='.py' or 'assets' in p.relative_to(root).parts)}
    return {'root':str(root),'files':files}

def cancellation_proof(path=PROOF,bridge_sha=None):
    path=Path(path)
    if not path.exists():return {'verified':False,'blocker':'Windows_worker_cancellation_proof_missing','path':str(path)}
    raw=path.read_bytes();value=json.loads(raw);case=value.get('successful_case',{})
    lifecycle=case.get('lifecycle',{})
    good=value.get('schema')=='pyrua-surrol-codex-windows-cancel-proof-v1' and value.get('passed') is True and \
        value.get('scope')=='caller_disconnect_after_first_sse_chunk' and value.get('bridge_source_sha256')==bridge_sha and \
        lifecycle.get('worker_exit_within_10s_without_harness_termination') is True
    return dict(verified=good,path=str(path),sha256=digest_bytes(raw),scope=value.get('scope'),
        bridge_source_sha256=value.get('bridge_source_sha256'),
        blocker=None if good else 'Windows_cancellation_proof_identity_or_result_mismatch',
        limitation='Caller disconnect only; listener TERM in flight is not independently proven. Exact owned-worker fallback remains available and separately reported.')

def lifecycle_proof(impl):
    path=ROOT/'tests/evidence/lifecycle-proof-final.json'
    if not path.exists():return {'verified':False,'blocker':'new_owner_controller_lifecycle_proof_missing','path':str(path)}
    raw=path.read_bytes();value=json.loads(raw)
    good=value.get('schema')=='native-codex-live-owner-lifecycle-proof-v1' and value.get('passed') is True and value.get('implementation')==impl
    return {'verified':good,'blocker':None if good else 'new_owner_controller_lifecycle_proof_not_current',
        'path':str(path),'sha256':digest_bytes(raw),'scope':'benign Windows exact-owner cleanup plus Linux detached cgroup and stale-monitor cleanup; no API/simulator'}

def prepare(run_id):
    if not re.fullmatch(r'[a-z0-9][a-z0-9-]{2,60}',run_id):raise ValueError('invalid_run_id')
    impl=implementation();sources=source_identity();env=environment();proof=cancellation_proof(bridge_sha=file_hash(BRIDGE));lifecycle=lifecycle_proof(impl)
    blockers=[]
    if not proof['verified']:blockers.append(proof['blocker'])
    if not lifecycle['verified']:blockers.append(lifecycle['blocker'])
    if str(Path(sys.executable).absolute())!=PYTHON:blockers.append('prepare_with_stable_SurRoL_python')
    if file_hash(CODEX)!=CODEX_SHA:blockers.append('Codex_binary_hash_mismatch')
    if file_hash(CATALOG)!=CATALOG_SHA:blockers.append('catalog_hash_mismatch')
    if impl.get('frozen/buffered_guard.py')!=FROZEN_GUARD_SHA:blockers.append('frozen_guard_hash_mismatch')
    run_root='/home/robotics/projects/pyrua-native-surrol-preflight/'+run_id
    owner_relative='_internal/native_codex_live/owners/'+run_id
    config_template=codex_config('${GUARD_PORT}')
    identity=dict(schema='native-surrol-codex-one-case-plan-v1',run_id=run_id,contract=CONTRACT,
        run_root=run_root,unit_name='pyrua-native-codex-'+run_id+'.service',
        owner_windows_root='E:\\so101\\project_trials\\pyrua-surrol\\'+owner_relative.replace('/','\\'),
        owner_linux_root=str(REPO/owner_relative),repository=str(REPO),implementation=impl,sources=sources,
        environment=env,surrol=surrol_identity(),bridge_cancellation_proof=proof,owner_lifecycle_proof=lifecycle,
        protocol_document={'path':str(PROTOCOL),'sha256':file_hash(PROTOCOL)},
        codex_binary={'path':CODEX,'sha256':file_hash(CODEX)},
        catalog={'path':str(CATALOG),'sha256':file_hash(CATALOG)},
        config_template=config_template,config_template_sha256=digest_bytes(config_template.encode()),
        windows_python=WINDOWS_EXE,windows_cpa_config_path=WINDOWS_CONFIG,
        windows_config_contents_read=False,credential_file=run_root+'/credentials/bridge.token',
        approved_exposed_auxiliary_schemas=['list_mcp_resources','list_mcp_resource_templates','read_mcp_resource','request_user_input'],
        prohibited_actual_calls='Any auxiliary or non-native Python/finish tool; guard rejects before release',
        scope='restricted-builtin native Codex/MCP technical integration; not paper-exact capabilities or benchmark success rate',
        readiness={'blockers':blockers,'ready':not blockers})
    return {'identity':identity,'plan_sha256':digest(identity),'executed':False}

def verify(plan,expected_sha=None):
    identity=plan['identity']
    if digest(identity)!=plan.get('plan_sha256') or (expected_sha is not None and expected_sha!=plan['plan_sha256']):raise ValueError('plan_hash_mismatch')
    if identity['contract']!=CONTRACT:raise ValueError('contract_mismatch')
    if identity['implementation']!=implementation():raise ValueError('implementation_drift')
    if identity['sources']!=source_identity():raise ValueError('source_drift')
    if identity['environment']!=environment():raise ValueError('environment_drift')
    if identity['surrol']!=surrol_identity():raise ValueError('SurRoL_source_or_asset_drift')
    if file_hash(CODEX)!=identity['codex_binary']['sha256'] or file_hash(CATALOG)!=identity['catalog']['sha256']:raise ValueError('binary_or_catalog_drift')
    proof=identity['bridge_cancellation_proof']
    if not proof['verified'] or file_hash(proof['path'])!=proof['sha256']:raise ValueError('cancellation_proof_missing_or_drift')
    own=identity['owner_lifecycle_proof']
    if not own['verified'] or lifecycle_proof(identity['implementation'])!=own:raise ValueError('owner_lifecycle_proof_missing_or_drift')
    protocol=identity['protocol_document']
    if file_hash(protocol['path'])!=protocol['sha256']:raise ValueError('protocol_drift')
    if not identity['readiness']['ready']:raise ValueError('plan_not_ready')
    return identity

def main():
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path);p.add_argument('--run-id');p.add_argument('--verify',type=Path);a=p.parse_args()
    if a.verify:
        value=json.loads(a.verify.read_text(encoding='utf-8'));verify(value);print(json.dumps({'verified':True,'plan_sha256':value['plan_sha256']}));return
    if not a.out or not a.run_id:p.error('--out and --run-id are required to prepare')
    value=prepare(a.run_id);write_new(a.out,value)
    print(json.dumps({'prepared':True,'executed':False,'plan_sha256':value['plan_sha256'],'readiness':value['identity']['readiness']}))

if __name__=='__main__':main()
