print([a for a in dir(robo) if not a.startswith('__')])
for n in ['env','_env','robot','_robot','task_obj','_task','psm1','psm2','arms']:
    if hasattr(robo, n):
        v = getattr(robo, n)
        print('ATTR', n, type(v), [a for a in dir(v) if not a.startswith('__')][:60])