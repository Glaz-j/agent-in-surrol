print(robo.move_to([place[0],place[1],high],gripper=-1,step_clip=.8*u,max_steps=10))
if not robo.done:
    print(robo.set_gripper(False,steps=6))
print(robo.state())