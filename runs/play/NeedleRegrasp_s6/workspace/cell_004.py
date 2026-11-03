u = 0.01*robo.world_scale
gr = robo.set_gripper(False, arm=0, steps=2)
print('open0', gr)
a1 = robo.state(1)
print('hold1', a1.holding, 'jaw1', round(a1.jaw_opening,3), 'left', a1.steps_left, 'ach', tuple(round(v,4) for v in a1.achieved_goal))
if a1.holding:
    r = robo.move_to([a1.tip_pos[0], a1.tip_pos[1], a1.tip_pos[2]+0.04], -1.0, arm=1, step_clip=0.5*u, max_steps=4)
    print('lift', r.reached, round(r.final_dist,4), r.steps_used, tuple(round(v,4) for v in r.final_xyz))
    a1 = robo.state(1)
    print('hold1 after lift', a1.holding, 'left', a1.steps_left, 'ach', tuple(round(v,4) for v in a1.achieved_goal))
    d = [a1.tip_pos[i]-a1.achieved_goal[i] for i in range(3)]
    print('delta tip-ach', tuple(round(v,4) for v in d))
    goal = a1.desired_goal
    tgt = [goal[i]+d[i] for i in range(3)]
    print('carry target', tuple(round(v,4) for v in tgt))
    rp = robo.move_to_both([2.82, 0.05, 3.72], 1.0, tgt, -1.0, step_clip=0.7*u, max_steps=9)
    print('carry arm0', rp.first.reached, round(rp.first.final_dist,4), rp.first.steps_used, 'arm1', rp.second.reached, round(rp.second.final_dist,4), rp.second.steps_used, tuple(round(v,4) for v in rp.second.final_xyz))
    a1 = robo.state(1)
    print('after carry: dist', round(a1.goal_dist,5), 'hold', a1.holding, 'left', a1.steps_left, 'ach', tuple(round(v,4) for v in a1.achieved_goal), 'tip', tuple(round(v,4) for v in a1.tip_pos), 'done', robo.done)
else:
    print('HANDOFF FAILED: arm1 not holding')
    print('A0', robo.state(0))
    print('A1', robo.state(1))