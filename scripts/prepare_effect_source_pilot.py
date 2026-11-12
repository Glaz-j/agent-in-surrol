"""Declare additional source cohorts for the unchanged effect-recovery pilot."""
import argparse
import copy
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import repro.code_as_action
from repro.effect_recovery.suite import validate_manifest,sha
from repro.deployment.suite import SOURCES
from repro.confirmation.program import verify_source
from repro.offline.bundle import read,write_new
from repro.offline.identity import digest


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('parent',type=Path)
    p.add_argument('--out',type=Path,required=True)
    args=p.parse_args()
    parent=validate_manifest(args.parent)
    if parent['source']!=0 or len(parent['cases'])!=54:
        raise ValueError('original 54-case pilot required')
    args.out.mkdir(exist_ok=False,parents=True)
    cohorts=[]
    for source in (1,2):
        verify_source(read(ROOT/SOURCES[source]))
        m=copy.deepcopy(parent)
        m.pop('sha256')
        m.update(source=source,source_bundle=SOURCES[source],source_sha256=sha(ROOT/SOURCES[source]),
                 panel='additional-source-development',parent_manifest_sha256=sha(args.parent))
        m['notes']=['Same three tasks, three development scenes and six arms as the source-zero pilot.',
           'Different source-generation seeds; not identical-prompt model sampling replicates.',
           'Development scenes include each source generation scene; not an independent generalization test.',
           'No algorithm change or source selection by outcome. All failed attempts retained.',
           'No full benchmark is launched by this source pilot.']
        m['sha256']=digest(m)
        folder=args.out/f'source{source}'
        folder.mkdir()
        write_new(folder/'manifest.json',m)
        cohorts.append({'source':source,'manifest':(folder/'manifest.json').resolve().relative_to(ROOT).as_posix(),
                        'sha256':sha(folder/'manifest.json'),'cases':len(m['cases'])})
    declaration={'schema':'effect-source-pilot-declaration-v1','new_cohorts':cohorts,
      'retained_source0_manifest':args.parent.resolve().relative_to(ROOT).as_posix(),
      'retained_source0_sha256':sha(args.parent),'new_attempts':108,'reused_attempts':54,
      'promotion_gate':{'zero_paired_regressions_vs_recover_in_each_source':True,
        'zero_paired_regressions_vs_fusion_in_each_source':True,
        'at_least_one_gain_vs_fusion_outside_selected_diagnostic':True,
        'shared_success_steps_no_higher_than_recover_in_each_source':True,
        'all_audits_complete':True},
      'gate_scope':'Exploratory go/no-go screen, not a statistical guarantee; failure prevents full benchmark launch.'}
    declaration['sha256']=digest(declaration)
    write_new(args.out/'declaration.json',declaration)
    print(json.dumps({'new_attempts':108,'reused_attempts':54,'sha256':declaration['sha256']}))


if __name__=='__main__':
    main()
