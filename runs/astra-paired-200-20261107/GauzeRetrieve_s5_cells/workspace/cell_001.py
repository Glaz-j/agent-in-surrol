s = robo.state(); print(s)
g = np.array(s.grasp_point); u = .01*s.world_scale; goal = np.array(s.desired_goal)
print('Plan: hover 8 steps, descend 9, close 4, lift 9, transport 7, goal approach 3; <=40 steps.')
print(robo.move_to([g[0], g[1], g[2]+2.5*u], gripper=1, step_clip=.8*u, max_steps=12))