"""Verify frozen source bytes without importing the simulator or model client."""
from __future__ import annotations
import argparse,hashlib,io,json
from pathlib import Path,PurePosixPath
import tarfile

def sha(raw):return hashlib.sha256(raw).hexdigest()

def require(condition,message):
    if not condition:raise ValueError(message)

def canonical(value):
    return (json.dumps(value,sort_keys=True,indent=2,ensure_ascii=False)+'\n').encode()

def source_map(protocol):
    combined={}
    for source in (protocol['sources']['agent_runtime']['shared_sources_and_assets']['files'],
                   protocol['sources']['agent_runtime']['evaluation_sources'],
                   protocol['sources']['campaign_and_panels']):
        for name,digest in source.items():
            require(name not in combined or combined[name]==digest,'conflicting source pin')
            combined[name]=digest
    return combined

def verify_bytes(packed,manifest,protocol,amendment):
    require(sha(packed)==manifest['archive_sha256'],'archive hash differs')
    require(manifest['protocol_sha256']==protocol['sha256'],'protocol identity differs')
    unsigned=dict(protocol);unsigned.pop('sha256')
    require(sha(canonical(unsigned))==protocol['sha256'],'protocol semantic hash differs')
    unsigned=dict(amendment);unsigned.pop('sha256')
    require(sha(canonical(unsigned))==amendment['sha256'],'amendment semantic hash differs')
    require(amendment['parent_protocol_sha256']==protocol['sha256'],'amendment parent differs')
    require(manifest['amendment_sha256']==amendment['sha256'],'amendment identity differs')
    declared=manifest['members'];members={}
    with tarfile.open(fileobj=io.BytesIO(packed),mode='r:gz') as archive:
        for entry in archive.getmembers():
            name=entry.name;path=PurePosixPath(name)
            require(entry.isfile() and name not in members,'non-file or duplicate member')
            require(not path.is_absolute() and '..' not in path.parts and '\\' not in name
                    and path.parts[0] in ('base','overlay','metadata','licenses','reproduction'),
                    'unsafe member path')
            require(name in declared,'undeclared member')
            raw=archive.extractfile(entry).read()
            require(len(raw)==declared[name]['bytes'] and sha(raw)==declared[name]['sha256'],
                    'member bytes differ: '+name)
            members[name]=raw
    require(set(members)==set(declared),'member coverage differs')
    require(sha(members['metadata/protocol.json'])==manifest['protocol_file_sha256'],
            'protocol file bytes differ')
    require(json.loads(members['metadata/protocol.json'])==protocol,'archived protocol differs')
    require(sha(members['metadata/amendment.json'])==manifest['amendment_file_sha256'],
            'amendment file bytes differ')
    require(json.loads(members['metadata/amendment.json'])==amendment,'archived amendment differs')
    base=source_map(protocol)
    require({n[5:] for n in members if n.startswith('base/')}==set(base),'base source coverage differs')
    for name,digest in base.items():
        require(sha(members['base/'+name])==digest,'frozen base source differs: '+name)
    overlays={}
    for name,change in amendment['changes'].items():
        require(change['before']==base.get(name),'amendment before pin differs: '+name)
        overlays[name]=change['after']
    for name,digest in amendment['support_sources'].items():
        require(name not in overlays or overlays[name]==digest,'conflicting overlay pin')
        overlays[name]=digest
    require({n[8:] for n in members if n.startswith('overlay/')}==set(overlays),
            'amendment overlay coverage differs')
    for name,digest in overlays.items():
        require(sha(members['overlay/'+name])==digest,'frozen overlay differs: '+name)
    active=dict(base);active.update(overlays)
    require(manifest['base_source_files']==len(base) and manifest['amended_source_files']==len(active),
            'source counts differ')
    require('licenses/SurRoL-LICENSE' in members and 'licenses/PyRUA-Lean-LICENSE' in members,
            'upstream license coverage differs')
    return {'status':'all_frozen_source_bytes_verified','base_source_files':len(base),
            'overlay_files':len(overlays),'amended_source_files':len(active),
            'archive_files':len(members),'model_requests':0,'environment_executions':0,
            'interpretation':'Exact original and amended runtime/scenario source and asset bytes; no installation, inference or performance replication is claimed by this check.'}

if __name__=='__main__':
    here=Path(__file__).resolve().parent;repo=here.parents[1]
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--capsule',type=Path,default=here)
    parser.add_argument('--protocol',type=Path,default=repo/'results/agent-evaluation-formal-v1-20261117/protocol.json')
    parser.add_argument('--amendment',type=Path,default=repo/'results/agent-evaluation-formal-v1-20261117/amendments/ecm-language-cache-v1.json')
    args=parser.parse_args()
    manifest=json.loads((args.capsule/'manifest.json').read_bytes())
    require(manifest['verifier_sha256']==sha(Path(__file__).read_bytes()),'verifier identity differs')
    print(json.dumps(verify_bytes((args.capsule/'sources.tar.gz').read_bytes(),manifest,
                                 json.loads(args.protocol.read_bytes()),json.loads(args.amendment.read_bytes()))))
