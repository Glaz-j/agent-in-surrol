s=robo.state(); print(s)
g=np.array(s.grasp_point); goal=np.array(s.desired_goal); u=0.01*s.world_scale
print('Plan: hover 8, descend 9, close 4, lift 9, translate 4, goal 3 steps, about 37 total.')
print(robo.move_to([g[0],g[1],g[2]+2.5*u],gripper=1,step_clip=0.8*u,max_steps=12))