now=robo.state(); target=goal+np.array(now.tip_pos)-np.array(now.achieved_goal)
print(robo.move_to(target.tolist(),gripper=-1,step_clip=u,max_steps=3))
print(robo.state())