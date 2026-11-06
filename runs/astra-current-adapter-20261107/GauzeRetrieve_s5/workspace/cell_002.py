if robo.state().holding:
    print('transport',robo.move_to([goal[0],goal[1],high],gripper=-1,step_clip=0.8*u,max_steps=12))
    if not robo.done:
        print('goal',robo.move_to(goal.tolist(),gripper=-1,step_clip=0.4*u,max_steps=8))
    if not robo.done:
        print('release',robo.set_gripper(False,steps=4))
print(robo.state())