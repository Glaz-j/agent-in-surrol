u = 0.01*robo.world_scale
try:
    a1 = robo.state(1)
    L1 = tuple(a1.achieved_goal)
    print('left', a1.steps_left, 'L1', tuple(round(v,4) for v in L1), 'tip', tuple(round(v,4) for v in a1.tip_pos), 'obj', tuple(round(v,4) for v in a1.object_pos))
    r1 = robo.move_to([L1[0]+0.004, L1[1], L1[2]], 1.0, arm=1, step_clip=1.0*u, max_steps=3)
    print('desc', r1.reached, round(r1.final_dist,4), r1.steps_used, tuple(round(v,4) for v in r1.final_xyz))
    g = robo.set_gripper(True, arm=1, steps=3)
    print('grip', g)
    a1 = robo.state(1)
    print('jaw', round(a1.jaw_opening,3), 'hold', a1.holding, 'L1', tuple(round(v,4) for v in a1.achieved_goal), 'tip', tuple(round(v,4) for v in a1.tip_pos), 'left', a1.steps_left, 'done', robo.done)
    if not robo.done and a1.steps_left > 0:
        d = [a1.tip_pos[i]-a1.achieved_goal[i] for i in range(3)]
        tgt = [a1.desired_goal[i]+d[i] for i in range(3)]
        print('d', tuple(round(v,4) for v in d), 'tgt', tuple(round(v,4) for v in tgt))
        r2 = robo.move_to(tgt, -1.0, arm=1, step_clip=1.0*u, max_steps=a1.steps_left)
        print('carry', r2.reached, round(r2.final_dist,4), r2.steps_used, tuple(round(v,4) for v in r2.final_xyz))
        a1 = robo.state(1)
        print('END dist', round(a1.goal_dist,5), 'done', robo.done, 'hold', a1.holding, 'left', a1.steps_left, 'ach', tuple(round(v,4) for v in a1.achieved_goal))
except BaseException as e:
    print('EPISODE EVENT:', type(e).__name__, e)
    print('done', robo.done)