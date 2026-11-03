u = 0.05
def st(): return robo.state(0), robo.state(1)
s0, s1 = st()
# Phase 1: nudge psm1 back so link1.y lands exactly on the task's handoff line (-0.0866)
r = robo.move_to([2.94348, 0.0828, 3.61602], gripper=-1.0, arm=0, step_clip=0.05, max_steps=3, tol=0.003)
print('nudge', r.reached, [round(v,4) for v in r.final_xyz], r.steps_used)
s0, s1 = st()
print('link1', tuple(round(v,4) for v in s0.achieved_goal), 'gd', round(s0.goal_dist,4), 'tip0', tuple(round(v,4) for v in s0.tip_pos))
g = s1.grasp_point
gx, gy, gz = g[0]+0.004, g[1], g[2]
print('grasp1', tuple(round(v,4) for v in g), '-> grip target', (round(gx,4), round(gy,4), round(gz,4)), 'tip1', tuple(round(v,4) for v in s1.tip_pos))
# Phase 2: psm2 hover above the grasp point
r = robo.move_to([gx, gy, gz+0.008], gripper=1.0, arm=1, step_clip=0.05, max_steps=8, tol=0.003)
print('hover', r.reached, [round(v,4) for v in r.final_xyz], round(r.final_dist,4), r.steps_used)
# Phase 3: slow descent
r = robo.move_to([gx, gy, gz], gripper=1.0, arm=1, step_clip=0.015, max_steps=5, tol=0.002)
print('descend', r.reached, [round(v,4) for v in r.final_xyz], round(r.final_dist,4), r.steps_used)
# Phase 4: close
gr = robo.set_gripper(True, arm=1, steps=4)
print('close', round(gr.jaw_opening_start,3), '->', round(gr.jaw_opening_final,3), 'blocked', gr.jaws_blocked, 'constr', gr.grasp_constraint, 'steps', gr.steps_used)
s1 = robo.state(1)
print('post-close tip1', tuple(round(v,4) for v in s1.tip_pos), 'holding1', s1.holding, 'steps_left', s1.steps_left)
if gr.jaw_opening_final > 0.08:
    s0 = robo.state(0); t = s0.tip_pos
    r = robo.move_to([t[0]-0.15, t[1], t[2]], gripper=1.0, arm=0, step_clip=0.05, max_steps=4, tol=0.003)
    print('psm1 retreat -x', r.reached, [round(v,4) for v in r.final_xyz], r.steps_used)
    s1 = robo.state(1); t1 = s1.tip_pos
    r = robo.move_to([t1[0], t1[1], t1[2]+0.05], gripper=-1.0, arm=1, step_clip=0.02, max_steps=4, tol=0.003)
    print('psm2 lift', r.reached, [round(v,4) for v in r.final_xyz], r.steps_used)
    s0, s1 = st()
    print('AFTER HANDOFF holding1', s1.holding, 'holding0', s0.holding, 'link1', tuple(round(v,4) for v in s1.achieved_goal), 'gd', round(s1.goal_dist,4), 'steps_left', s1.steps_left)
else:
    print('CLOSE LOOKS BAD - psm1 kept holding')