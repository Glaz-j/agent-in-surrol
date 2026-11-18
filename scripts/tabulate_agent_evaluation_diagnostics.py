"""Export trace-audited diagnostic tables without changing trial outcomes."""
from __future__ import annotations
import hashlib,json
from pathlib import Path
from scripts.tabulate_agent_evaluation import LABELS, METHODS, EFFORTS, number

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def summarize_execution(rows):
    """Observed API activity; missing records are not zero-call episodes."""
    metrics = {}
    for name in ('env_steps', 'observation_calls', 'stateful_calls',
                 'unsuccessful_tool_turns', 'unsuccessful_primitive_calls'):
        values = [r.get(name) if name == 'env_steps' else r['events'].get(name) for r in rows]
        if any(v is not None and (type(v) is not int or v < 0) for v in values):
            raise ValueError('invalid execution count: ' + name)
        known = [v for v in values if v is not None]
        metrics[name] = {'observed': len(known), 'unknown': len(rows) - len(known),
                         'known_sum': sum(known),
                         'mean_observed': sum(known) / len(known) if known else None,
                         'episodes_with_positive_count': sum(v > 0 for v in known)}
    return {'attempted': len(rows), 'confirmed_completions': sum(r['signals']['native_success'] is True for r in rows),
            'metrics': metrics}

def tabulate_diagnostics(analysis, phases, outcomes, codeact, out, interim=False):
    paths={k:Path(v) for k,v in dict(analysis=analysis,phases=phases,outcomes=outcomes,codeact=codeact).items()}
    a,p,o,c=(json.loads(paths[k].read_bytes()) for k in ('analysis','phases','outcomes','codeact'))
    for d in (p,o,c):
        if d['protocol_sha256']!=a['protocol_sha256']:raise ValueError('diagnostic protocol mismatch')
    for d in (p,o):
        if d['audited_episodes']!=a['audited_episodes'] or d['full_matrix_audited']!=a['full_matrix_audited']:
            raise ValueError('diagnostic coverage mismatch')
    if not interim and not a['full_matrix_audited']:raise ValueError('complete matrix required')
    if not o['cause_review_complete'] or o['cause_review_queue']:raise ValueError('manual failure review incomplete')
    if p['outcome_index_sha256']!=sha(paths['outcomes']):raise ValueError('phase/outcome identity mismatch')
    if a['batch_provenance']!=p['batch_provenance'] or a['batch_provenance']!=o['batches']:
        raise ValueError('diagnostic batch mismatch')
    for g in a['groups']:
        selected=[r for r in o['rows'] if all(r['case'][k]==g[k] for k in ('panel','method','effort'))]
        if g['attempted']!=len(selected) or g['confirmed_native_successes']!=sum(r['signals']['native_success'] is True for r in selected):
            raise ValueError('analysis group counts differ from outcome index')
    if sum(g['attempted'] for g in a['groups'])!=a['audited_episodes']:
        raise ValueError('analysis group coverage mismatch')
    expected={r['case']['id'] for r in o['rows'] if r['case']['method']=='codeact'}
    if (c['audited_campaign_episodes']!=a['audited_episodes'] or c['codeact_episodes']!=len(expected)
            or {r['case']['id'] for r in c['rows']}!=expected or len(c['rows'])!=len(expected)
            or c['episodes_with_mapping_mismatch']):
        raise ValueError('CodeAct coverage or response mapping mismatch')
    indexed={r['case']['id']:r for r in o['rows']}
    for row in c['rows']:
        event=indexed[row['case']['id']]
        if row['case']!=event['case'] or row['native_success'] is not event['signals']['native_success']:
            raise ValueError('CodeAct case or verdict mismatch')
        if any(row['source'][k]!=event['source'][k] for k in ('archive','archive_sha256','member_prefix')):
            raise ValueError('CodeAct archive identity mismatch')
        if row['source']['inspected_member_sha256'].get('result.json')!=event['source']['result_sha256']:
            raise ValueError('CodeAct result identity mismatch')
    files={}
    ordered_groups = sorted(a['groups'], key=lambda g:
        (('B0', 'B1', 'B2', 'B3').index(g['panel']),
         METHODS.index(g['method']), EFFORTS.index(g['effort'])))
    def rows(name,values,note):
        files[name]=('% '+note+'\n'+'\n'.join(' & '.join(r)+r' \\' for r in values)+'\n').encode()
    groups={(g['panel'],g['method'],g['effort']):g for g in p['groups']}
    for name,keys in [('phases-b0.tex',[('B0',m,e) for m in METHODS for e in EFFORTS]),
                      ('phases-other.tex',[(b,m,'high') for b in ('B1','B2','B3') for m in METHODS])]:
        values=[]
        for b,m,e in keys:
            g=groups.get((b,m,e))
            if g is None:continue
            label=LABELS[m] if b=='B0' else b+': '+LABELS[m]
            values.append([label,e,*[number(g['times'][t]['mean_observed'])+' ('+str(g['times'][t]['observed'])+')'
                for t in ('request_wait_s','tool_turn_elapsed_s','protocol_return_time_s','process_wall_s')]])
        rows(name,values,'All-attempt mean seconds (observed n). Request wait, tool-turn elapsed, protocol return and process wall overlap and are not additive. Unknown durations remain missing.')
    values=[]
    for g in ordered_groups:
        if g['method'] not in ('react','cap'):continue
        activity=g['mechanism_activity'];think=activity['explicit_think']
        values.append([g['panel'],LABELS[g['method']],g['effort'],str(g['attempted']),
            str(activity['helper_generation_requests']) if g['method']=='cap' else '---',
            str(think['known_sum']) if think['applicable'] else '---',
            str(think['positive_action_episodes']) if think['applicable'] else '---',
            str(think['unknown_episodes']) if think['applicable'] else '---'])
    rows('mechanism-activity.tex',values,'Panel; method; effort; attempts; helper requests (CaP); visible think actions, episodes with positive think, unknown think counts (ReAct). Inapplicable entries are dashes.')
    execution = []
    for g in ordered_groups:
        selected = [r for r in o['rows'] if all(r['case'][k] == g[k] for k in ('panel', 'method', 'effort'))]
        execution.append({**{k: g[k] for k in ('panel', 'method', 'effort')}, **summarize_execution(selected)})
    for name, normal in (('execution-b0.tex', True), ('execution-other.tex', False)):
        values = []
        for g in execution:
            if (g['panel'] == 'B0') != normal:
                continue
            label = LABELS[g['method']] if normal else g['panel'] + ': ' + LABELS[g['method']]
            metrics = g['metrics']
            means = [number(metrics[k]['mean_observed']) + ' (' + str(metrics[k]['observed']) + ')'
                     for k in ('env_steps', 'observation_calls', 'stateful_calls')]
            errors = [str(metrics[k]['episodes_with_positive_count']) + '/' + str(metrics[k]['observed'])
                      for k in ('unsuccessful_tool_turns', 'unsuccessful_primitive_calls')]
            values.append([label, g['effort'], str(g['confirmed_completions']) + '/' + str(g['attempted']), *means, *errors])
        rows(name, values, 'Method (other panels prefixed); effort; completions/attempts; mean environment steps, read API calls, stateful API calls (observed n); episodes with a recorded tool/primitive error over observed episodes. Missing events stay unknown. Geometric misses are not API errors; nested tool and primitive errors are not additive.')
    files['execution-summary.json'] = (json.dumps({'schema': 'surrol-agent-execution-summary-v1',
        'groups': execution,
        'interpretation': 'Descriptive all-attempt activity with observed denominators. Stateful means mutation-capable API, not necessarily nonzero physical motion. A recorded ok=false is an API/execution error; a normally returning missed motion target is not. Counts do not infer semantic retry or program revision from another call.'}, indent=2) + '\n').encode()
    categories=('native_success','task_incomplete_at_return','environment_horizon','provider_error','host_or_process_error')
    values=[]
    for b in ('B0','B1','B2','B3'):
        selected=[r for r in o['rows'] if r['case']['panel']==b]
        counts=[sum(r['terminal_category']==k for r in selected) for k in categories]
        assert sum(counts)==len(selected)
        values.append([b,str(len(selected)),*[str(n) for n in counts]])
    rows('terminal-categories.tex',values,'Panel; attempts; benchmark completion; incomplete normal return; environment horizon; provider interruption; host/process error. Legacy native_success category includes ActiveTrack adapter survival.')
    counts={k:o['terminal_categories'].get(k,0) for k in categories}
    numbers={'IncompleteNormalReturns':counts['task_incomplete_at_return'],
        'EnvironmentHorizonStops':counts['environment_horizon'],
        'ProviderInterruptions':counts['provider_error'],
        'HostProcessErrors':counts['host_or_process_error'],
        'UnknownUsageRequests':sum(g['usage']['total_tokens']['unknown_records'] for g in a['groups']),
        'ReportedTotalTokens':sum(g['usage']['total_tokens']['known_sum'] for g in a['groups']),
        'RequiredFailureReviews':o['cause_review_required_cases'],
        'CodeActAuditedEpisodes':c['codeact_episodes'],
        'CodeActIdenticalBlockEpisodes':c['episodes_with_identical_blocks_within_response'],
        'CodeActMultiBlockEpisodes':c['episodes_with_multiple_blocks'],
        'CodeActUnavailableMappings':c['episodes_with_mapping_unavailable'],
        'CodeActIncompleteResponses':c['episodes_with_incomplete_response_coverage'],
        'CaPHelperRequests':sum(g['mechanism_activity']['helper_generation_requests'] for g in a['groups'] if g['method']=='cap'),
        'ReActVisibleThinkActions':sum(g['mechanism_activity']['explicit_think']['known_sum'] for g in a['groups'] if g['method']=='react')}
    files['diagnostic-data.tex']=('\n'.join('\\newcommand{\\'+k+'}{'+str(v)+'}' for k,v in numbers.items())+'\n').encode()
    out=Path(out);out.mkdir(parents=True,exist_ok=False)
    for name,raw in files.items():(out/name).write_bytes(raw)
    manifest={'schema':'surrol-agent-evaluation-diagnostic-tables-v1','audited_episodes':a['audited_episodes'],
        'full_matrix_audited':a['full_matrix_audited'],'inputs':{k:sha(v) for k,v in paths.items()},
        'source_sha256':sha(__file__),'outputs':[{'path':n,'sha256':sha(out/n)} for n in files]}
    (out/'diagnostics.json').write_bytes((json.dumps(manifest,indent=2)+'\n').encode())
    return manifest
