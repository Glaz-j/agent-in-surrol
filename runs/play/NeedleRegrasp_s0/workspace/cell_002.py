import traceback
for name in ['STATE_TOOL','VLA_PRIMITIVES','SUMMARY_KEYS','NAME','WORLD_MAP_ARTIFACTS','IMAGE_ARTIFACTS',
             'RESULT_TYPES','CAMERAS','STATEFUL_TOOLS','ABSENT_MEMBERS','VLA_REFERENCE_EDITS','SHOW_RESOLUTION']:
    try:
        v = getattr(robo, name, '<missing>')
        print(name, '::', type(v).__name__, '::', repr(v)[:500])
    except Exception as e:
        print(name, 'ERR', repr(e))
try:
    print('world_map attr:', type(robo.world_map).__name__, repr(robo.world_map)[:1500])
except Exception as e:
    print('world_map ERR', repr(e))
print('privates:', [a for a in dir(robo) if a.startswith('_') and not a.startswith('__')])
for cand in ['_env','env','_robot','robot','_sim','sim','_task','task_env','_task_env']:
    try:
        v = getattr(robo, cand, '<missing>')
        print('cand', cand, type(v).__name__, repr(v)[:200])
    except Exception as e:
        print('cand', cand, 'ERR', repr(e))
print('state dir:', [a for a in dir(robo.state(0)) if not a.startswith('__')])