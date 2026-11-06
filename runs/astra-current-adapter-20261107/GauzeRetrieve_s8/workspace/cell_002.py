print('lift',robo.move_to([g[0],g[1],high],gripper=-1,max_steps=12))
s=robo.state(); print(s)
if s.holding and not robo.done:
    print('translate',robo.move_to([goal[0],goal[1],high],gripper=-1,step_clip=0.8*u,max_steps=6))
    if not robo.done:
        print('goal',robo.move_to(goal.tolist(),gripper=-1,step_clip=0.4*u,max_steps=8))
print('final',robo.state())