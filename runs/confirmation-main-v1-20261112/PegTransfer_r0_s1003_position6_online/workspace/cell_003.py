print('transport',robo.move_to([place[0],place[1],high],-1,step_clip=0.8*u,max_steps=12))
print(robo.state())
if not robo.done:
    print('release',robo.set_gripper(False,steps=6))
print(robo.state())