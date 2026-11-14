"""Keep frozen Linux evidence names portable in Git using a hashed tar archive.

The adaptive native study used `aux` for auxiliary executions. Windows reserves this
component (including aux.json), so those original bytes travel in an archive.
Restore them under WSL before replaying the audit on a fresh checkout.
"""
import argparse
import gzip
import hashlib
import io
import json
import os
from pathlib import Path,PurePosixPath
import subprocess
import tarfile
import sys

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from repro.program_learning.artifacts import sha,seal,verify_seal,write_new,read


def reserved(path):
    names={'AUX','CON','PRN','NUL',*[f'COM{i}' for i in range(1,10)],*[f'LPT{i}' for i in range(1,10)]}
    return any(part.split('.')[0].upper() in names for part in PurePosixPath(path).parts)


def package(destination, input_map):
    # The source is a closed, fully audited input map, not live job output.
    input_map=input_map.resolve()
    inventory=read(input_map)
    proof=read(input_map.with_name('mirror-verification-001.json'))
    audit_path=input_map.with_name('final-audit.json')
    audit=read(audit_path)
    if (not proof['audit_valid'] or not proof['source_and_mirror_unchanged']
        or not proof['study_inventory_unchanged'] or proof['input_map_sha256']!=sha(input_map)
        or proof['audit_sha256']!=sha(audit_path) or not audit['audit_valid'] or not audit['complete_valid']):
        raise ValueError('closed complete-audit input map required')
    study=inventory['study']
    if not study.startswith('runs/adaptive-monitor-factorial-') or len(PurePosixPath(study).parts)!=2:
        raise ValueError('unexpected study scope')
    if inventory['manifest_sha256']!=audit['manifest_sha256'] or proof['manifest_sha256']!=audit['manifest_sha256']:
        raise ValueError('audited study binding differs')
    names=sorted(p for p in inventory['file_sha256'] if p.startswith(study+'/') and reserved(p))
    if not names:raise ValueError('no reserved native evidence in audited map')
    destination=destination.resolve()
    if not destination.is_relative_to(ROOT/'results'):raise ValueError('archive must be in repository results')
    destination.parent.mkdir(parents=True,exist_ok=True);files={}
    with destination.open('xb') as raw, gzip.GzipFile(filename='',mode='wb',fileobj=raw,mtime=0) as compressed, tarfile.open(fileobj=compressed,mode='w') as archive:
        for name in names:
            p=PurePosixPath(name)
            if '\n' in name or p.is_absolute() or '..' in p.parts:raise ValueError('invalid evidence path')
            source=ROOT/name
            # Extended paths access Linux-created reserved names on NTFS.
            if os.name=='nt':source=Path('\\\\?\\'+str(source))
            data=source.read_bytes();size=len(data)
            if hashlib.sha256(data).hexdigest()!=inventory['file_sha256'][name]:raise ValueError('source differs from completed audit')
            info=tarfile.TarInfo(name);info.size=len(data);info.mode=0o644;info.mtime=0
            archive.addfile(info,io.BytesIO(data));files[name]={'sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data)}
    manifest=seal({'schema':'portable-native-evidence-v1','archive':destination.relative_to(ROOT).as_posix(),
        'archive_sha256':sha(destination),'files':files,'restore':'Run this script --restore MANIFEST in WSL; existing matching files are left intact.'})
    mp=destination.with_suffix(destination.suffix+'.json');write_new(mp,manifest)
    return {'archive':manifest['archive'],'files':len(files),'bytes':destination.stat().st_size,'manifest':mp.relative_to(ROOT).as_posix()}


def restore(manifest_path):
    if os.name=='nt':raise ValueError('native evidence requires Linux/WSL paths')
    manifest=verify_seal(read(manifest_path));archive=ROOT/manifest['archive']
    if sha(archive)!=manifest['archive_sha256']:raise ValueError('archive hash mismatch')
    seen=set();created=0
    with tarfile.open(archive,'r:gz') as bundle:
        for member in bundle:
            p=PurePosixPath(member.name)
            if not member.isfile() or p.is_absolute() or '..' in p.parts or member.name not in manifest['files'] or member.name in seen:
                raise ValueError('unexpected archive member')
            seen.add(member.name);data=bundle.extractfile(member).read();spec=manifest['files'][member.name]
            if len(data)!=spec['bytes'] or hashlib.sha256(data).hexdigest()!=spec['sha256']:raise ValueError('member content mismatch')
            path=(ROOT/member.name).resolve()
            if not path.is_relative_to(ROOT/'runs') or not member.name.startswith('runs/adaptive-monitor-factorial-'):raise ValueError('restore outside intended study')
            if path.exists():
                if sha(path)!=spec['sha256']:raise ValueError('existing native evidence differs')
            else:
                path.parent.mkdir(parents=True,exist_ok=True)
                with path.open('xb') as f:f.write(data)
                created+=1
    if seen!=set(manifest['files']):raise ValueError('archive missing member')
    return {'verified_files':len(seen),'restored_files':created}


def main():
    p=argparse.ArgumentParser(description=__doc__);g=p.add_mutually_exclusive_group(required=True)
    g.add_argument('--package',type=Path);g.add_argument('--restore',type=Path)
    p.add_argument('--input-map',type=Path);a=p.parse_args()
    if a.package and a.input_map is None:p.error('--package requires --input-map')
    print(json.dumps(package(a.package,a.input_map) if a.package else restore(a.restore)))


if __name__=='__main__':main()
