high=g[2]+3.5*u
print('lift',robo.move_to([g[0],g[1],high],gripper=-1,max_steps=11))
s=robo.state(); print('lift state',s)
if s.holding and not robo.done:
    print('transport',robo.move_to([goal[0],goal[1],high],gripper=-1,step_clip=0.8*u,max_steps=8))
    if not robo.done:
        print('goal',robo.move_to(goal,gripper=-1,step_clip=0.4*u,max_steps=7))
    if not robo.done:
        print('release',robo.set_gripper(False,steps=4))