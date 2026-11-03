u = 0.01*robo.world_scale
s1 = robo.state(1)
gp = s1.grasp_point
print('grasp_point(1)=', gp, ' tip1=', s1.tip_pos, ' pitch1=', s1.tip_euler[1])
tx, ty, tz = gp[0] + 0.004, gp[1], gp[2]
print('target grasp xyz =', (tx, ty, tz))
r1 = robo.move_to([tx, ty, tz+0.03], +1.0, arm=1, target_pitch=-0.5236,
                  step_clip=0.6*u, max_steps=5, tol=0.002)
print('approach:', r1)
r2 = robo.move_to([tx, ty, tz], +1.0, arm=1, target_pitch=-0.5236,
                  step_clip=0.3*u, max_steps=4, tol=0.002)
print('descend:', r2)
g = robo.set_gripper(True, arm=1, steps=4)
print('close:', g)
for a in (0,1):
    s = robo.state(a)
    print(a, 'tip', s.tip_pos, 'euler', s.tip_euler, 'jaw', s.jaw_opening, 'holding', s.holding,
          'ach', s.achieved_goal, 'dist', s.goal_dist, 'left', s.steps_left)
print('done', robo.done)