p=robo.state().place_point
print(robo.move_to([p[0],p[1],high],-1,step_clip=0.8*u,max_steps=8))
if not robo.done:
    print(robo.set_gripper(False,steps=6))
print(robo.state())