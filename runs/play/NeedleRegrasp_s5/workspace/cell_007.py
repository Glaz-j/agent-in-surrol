s1 = robo.state(1); s0 = robo.state(0)
L = s1.achieved_goal; D = s0.desired_goal
tgt_grip = [L[0], L[1], L[2]]
print('grip target', [round(v,4) for v in tgt_grip], 'tip1', [round(v,4) for v in s1.tip_pos], 'left', s1.steps_left)
r1 = robo.move_to(tgt_grip, gripper=1.0, arm=1, step_clip=0.05, max_steps=8, tol=0.003)
print('descend', r1.reached, [round(v,4) for v in r1.final_xyz], round(r1.final_dist,4), r1.steps_used)
gr = robo.set_gripper(True, arm=1, steps=3)
print('close', round(gr.jaw_opening_start,3), '->', round(gr.jaw_opening_final,3), 'blk', gr.jaws_blocked, 'left', robo.state(1).steps_left)
if gr.jaw_opening_final > 0.05:
    s1 = robo.state(1); L2 = s1.achieved_goal; T2 = s1.tip_pos
    tgt = [T2[0] + D[0]-L2[0], T2[1] + D[1]-L2[1], T2[2] + D[2]-L2[2]]
    print('carry target', [round(v,4) for v in tgt], 'offset', [round(L2[i]-T2[i],4) for i in range(3)])
    r2 = robo.move_to(tgt, gripper=-1.0, arm=1, step_clip=0.05, max_steps=8, tol=0.012)
    s = robo.state(0)
    print('carry', r2.reached, [round(v,4) for v in r2.final_xyz], round(r2.final_dist,4), r2.steps_used, 'gd', round(s.goal_dist,4), 'done', robo.done, 'left', s.steps_left, 'achieved', [round(v,4) for v in s.achieved_goal])