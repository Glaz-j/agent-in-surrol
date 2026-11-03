u = 0.01*robo.world_scale
a1 = robo.state(1)
L1 = tuple(a1.achieved_goal)
print('link1 now', tuple(round(v,4) for v in L1), 'tip', tuple(round(v,4) for v in a1.tip_pos), 'left', a1.steps_left)
tx, ty = L1[0]+0.004, L1[1]
r1 = robo.move_to([tx, ty, a1.tip_pos[2]], 1.0, arm=1, step_clip=0.8*u, max_steps=3)
print('lat', r1.reached, round(r1.final_dist,4), r1.steps_used, tuple(round(v,4) for v in r1.final_xyz))
L1 = tuple(robo.state(1).achieved_goal)
print('link1 after lat', tuple(round(v,4) for v in L1))
r2 = robo.move_to([L1[0]+0.004, L1[1], L1[2]], 1.0, arm=1, step_clip=0.6*u, max_steps=9)
print('desc', r2.reached, round(r2.final_dist,4), r2.steps_used, tuple(round(v,4) for v in r2.final_xyz))
g = robo.set_gripper(True, arm=1, steps=3)
print('grip', g)
a1 = robo.state(1)
print('jaw', round(a1.jaw_opening,3), 'hold', a1.holding, 'ach', tuple(round(v,4) for v in a1.achieved_goal), 'tip', tuple(round(v,4) for v in a1.tip_pos), 'left', a1.steps_left)
if a1.jaw_opening < -0.05:
    r3 = robo.move_to([a1.tip_pos[0], a1.tip_pos[1], a1.tip_pos[2]+0.03], -1.0, arm=1, step_clip=0.5*u, max_steps=3)
    a1 = robo.state(1)
    print('lift', r3.reached, r3.steps_used, 'hold', a1.holding, 'left', a1.steps_left, 'ach', tuple(round(v,4) for v in a1.achieved_goal), 'tip', tuple(round(v,4) for v in a1.tip_pos))
    print('delta', tuple(round(a1.tip_pos[i]-a1.achieved_goal[i],4) for i in range(3)), 'dist', round(a1.goal_dist,4))
else:
    print('no grip signature')