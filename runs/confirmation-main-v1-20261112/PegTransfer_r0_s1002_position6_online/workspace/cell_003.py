p=np.array(robo.state().place_point)
print('Transport',robo.move_to([p[0],p[1],high],gripper=-1,step_clip=0.8*u,max_steps=8))
if not robo.done:
    print('Release onto peg',robo.set_gripper(False,steps=6))
print(robo.state())