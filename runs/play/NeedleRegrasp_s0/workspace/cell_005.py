u = 0.01*robo.world_scale
s0 = robo.state(0); s1 = robo.state(1)
T = np.array(s0.tip_pos); A = np.array(s0.achieved_goal)
d = (A - T); d = d/np.linalg.norm(d)
P = T + 0.06*d
print('T', T, 'A', A, 'd', d, 'P(t=0.06)', P)
tx, ty, tz = float(P[0]), float(P[1]), float(P[2])
r1 = robo.move_to([tx, ty, tz+0.03], +1.0, arm=1, target_pitch=-1.5708,
                  step_clip=0.6*u, max_steps=5, tol=0.002)
print('hover:', r1)
r2 = robo.move_to([tx, ty, tz], +1.0, arm=1, target_pitch=-1.5708,
                  step_clip=0.3*u, max_steps=4, tol=0.002)
print('descend:', r2)
g = robo.set_gripper(True, arm=1, steps=4)
print('close:', g)
s1 = robo.state(1); s0 = robo.state(0)
print('arm1 tip', s1.tip_pos, 'euler', s1.tip_euler, 'jaw', s1.jaw_opening)
print('arm0 tip', s0.tip_pos, 'jaw', s0.jaw_opening, 'holding', s0.holding)
print('achieved', s0.achieved_goal, 'dist', s0.goal_dist, 'left', s0.steps_left)