print('Translate',robo.move_to([goal[0],goal[1],g[2]+3.5*u],gripper=-1,step_clip=0.8*u,max_steps=8))
if not robo.done:
    print('To goal',robo.move_to(goal.tolist(),gripper=-1,max_steps=7))
print(robo.state())