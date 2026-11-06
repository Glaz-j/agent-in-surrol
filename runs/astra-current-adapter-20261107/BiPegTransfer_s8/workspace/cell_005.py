p=robo.state(0).place_point; print('deliver',robo.move_to([p[0],p[1],3.6912],-1,arm=0,step_clip=.035,max_steps=10)); print(robo.state(0)); if_done=robo.done
if not if_done:
    print('release',robo.set_gripper(False,arm=0,steps=6))
print(robo.state(0))