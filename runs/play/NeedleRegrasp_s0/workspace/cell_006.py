u = 0.01*robo.world_scale
s = robo.state(1); ag = list(s.achieved_goal); dg = list(s.desired_goal)
print('start step', s.step, 'left', s.steps_left, 'ag', ag, 'dg', dg, 'tip1', s.tip_pos)
r1 = robo.move_to(ag, +1.0, arm=1, target_pitch=-1.5708, step_clip=0.5*u, max_steps=5, tol=0.002)
print('approach', r1.reached, r1.final_xyz, r1.steps_used, 'angle', r1.final_angle, r1.angle_reached)
s = robo.state(1); ag2 = list(s.achieved_goal)
print('ag after approach', ag2, 'left', s.steps_left)
g = robo.set_gripper(True, arm=1, steps=3)
print('close', g)
ok = g.jaw_opening_final > 0.06
print('grasp ok?', ok, 'left', robo.state(1).steps_left)
if ok:
    s0 = robo.state(0); s1 = robo.state(1)
    t0 = list(s0.tip_pos); t1 = list(s1.tip_pos)
    rp = robo.move_to_both([t0[0]-0.06, t0[1], t0[2]+0.02], +1.0,
                           [t1[0], t1[1], t1[2]+0.03], -1.0,
                           step_clip=0.5*u, max_steps=3, tol=0.003)
    print('handover', rp.first.reached, rp.second.reached, 'steps', rp.first.steps_used)
    s1 = robo.state(1); s0 = robo.state(0)
    print('holding1', s1.holding, 'holding0', s0.holding, 'left', s1.steps_left, 'ag', s1.achieved_goal)
    if s1.holding:
        ag3 = list(s1.achieved_goal); dg3 = list(s1.desired_goal)
        delta = [dg3[i]-ag3[i] for i in range(3)]
        tgt = [s1.tip_pos[i]+delta[i] for i in range(3)]
        print('carry target', tgt, 'delta', delta)
        rc = robo.move_to(tgt, -1.0, arm=1, target_pitch=-1.5708, step_clip=0.6*u, max_steps=5, tol=0.002)
        print('carry', rc.reached, rc.final_xyz, rc.steps_used, 'dist', robo.state(1).goal_dist, 'done', robo.done)
        if not robo.done:
            gr = robo.set_gripper(False, arm=1, steps=2)
            print('release', gr)
print('END step', robo.state(1).step, 'left', robo.state(1).steps_left, 'dist', robo.state(1).goal_dist, 'done', robo.done)