names = [a for a in dir(robo) if not a.startswith('_')]
print(names)
for a in names:
    if a in ('state','move_to','move_to_both','set_gripper','home','task','done','world_scale','n_arms','env','robot','sim','psm1','psm2'):
        continue
    try:
        v = getattr(robo, a)
        if not callable(v):
            print('ATTR', a, '=', repr(v)[:200])
    except Exception as e:
        print('ERR', a, e)