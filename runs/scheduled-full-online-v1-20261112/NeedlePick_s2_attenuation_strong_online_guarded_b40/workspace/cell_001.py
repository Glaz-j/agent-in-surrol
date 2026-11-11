s = robo.state()
u = .01*s.world_scale
g = np.array(s.grasp_point)
goal = np.array(s.desired_goal)
high = g[2]+3.5*u
print(s)
print('hover',robo.move_to([g[0],g[1],g[2]+2.5*u],gripper=1,target_yaw=s.object_yaw,step_clip=.8*u,max_steps=12))