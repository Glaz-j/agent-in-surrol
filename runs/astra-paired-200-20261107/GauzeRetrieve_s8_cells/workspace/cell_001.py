s = robo.state()
print(s)
g = np.array(s.grasp_point); goal = np.array(s.desired_goal); u = 0.01*s.world_scale
print('Plan: hover 8-10 steps, descend 9, close 4, lift 9, goal 5: within 50.')
print(robo.move_to([g[0],g[1],g[2]+2.5*u], gripper=1, step_clip=0.8*u, max_steps=12))