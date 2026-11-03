u = 0.01 * robo.world_scale
s1 = robo.state(1)
gp = s1.grasp_point
print('descend psm2 to grasp_point', gp)
m = robo.move_to(list(gp), +1.0, arm=1, step_clip=0.4*u, max_steps=8)
print('descend:', m)
if m.reached:
    gr = robo.set_gripper(True, arm=1, steps=4)
    print('close psm2:', gr)
else:
    print('DESCENT STALLED - not closing')
s1 = robo.state(1)
show(s1, 'A1')
print('jaw_opening=', s1.jaw_opening, 'holding=', s1.holding, 'goal_dist=', s1.goal_dist)