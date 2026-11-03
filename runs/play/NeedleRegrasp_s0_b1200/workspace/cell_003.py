s1 = robo.state(1)
gp1 = s1.grasp_point
print('gp1 live', V(gp1), 'tip1', V(s1.tip_pos))
d = robo.move_to(list(gp1), 1.0, arm=1, step_clip=0.015, max_steps=4)
print('descend reached', d.reached, 'dist', round(float(d.final_dist),4), 'steps', d.steps_used, 'final', V(d.final_xyz), 'jaw', round(float(robo.state(1).jaw_opening),4))
if d.reached:
    g = robo.set_gripper(True, arm=1, steps=4)
    print('close A1: start', round(float(g.jaw_opening_start),4), 'final', round(float(g.jaw_opening_final),4),
          'blocked', g.jaws_blocked, 'constraint', g.grasp_constraint, 'steps', g.steps_used)
    s0 = robo.state(0); s1 = robo.state(1)
    print('before retreat: A0 tip', V(s0.tip_pos), 'A1 tip', V(s1.tip_pos), 'A1 holding', s1.holding, 'ach', V(s0.achieved_goal))
    # psm1 releases and retreats along -x only
    ret = robo.move_to([s0.tip_pos[0]-0.09, s0.tip_pos[1], s0.tip_pos[2]], 1.0, arm=0, step_clip=0.04, max_steps=3)
    print('retreat reached', ret.reached, 'dist', round(float(ret.final_dist),4), 'steps', ret.steps_used, 'final', V(ret.final_xyz))
s0 = robo.state(0); s1 = robo.state(1)
print('AFTER: step', s1.step, 'left', s1.steps_left)
for tag, s in (('A0', s0), ('A1', s1)):
    print(tag, 'tip', V(s.tip_pos), 'euler', V(s.tip_euler), 'jaw', round(float(s.jaw_opening),4))
    print(tag, 'grasp', V(s.grasp_point), 'place', V(s.place_point), 'ach', V(s.achieved_goal), 'gdist', round(float(s.goal_dist),4), 'holding', s.holding)
print('off1', V([s1.tip_pos[i]-s0.achieved_goal[i] for i in range(3)]))
print('done', robo.done)