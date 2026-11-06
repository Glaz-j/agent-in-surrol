s=robo.state(); print(s)
g=np.array(s.desired_goal)
print(robo.move_to([g[0],g[1],g[2]+0.10], gripper=1, step_clip=0.05,max_steps=15))