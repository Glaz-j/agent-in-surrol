print(robo.set_gripper(True,arm=1,steps=3))
print(robo.move_to([g1[0],g1[1],high],-1,arm=1,target_yaw=2.65104,step_clip=.05,max_steps=3))
print(robo.state(1))
if robo.state(1).holding:
 print('carry',robo.move_to([g1[0],-.025,high],-1,arm=1,target_yaw=2.65104,step_clip=.05,max_steps=5))
 print(robo.state(0)); print(robo.state(1))