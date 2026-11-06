b=robo.state(1); print('retreat donor',robo.move_to([b.tip_pos[0],b.tip_pos[1],3.725],1,arm=1,step_clip=.035,max_steps=3)); a=robo.state(0); p=a.place_point; print('deliver',robo.move_to([p[0],p[1],high],-1,arm=0,step_clip=.035,max_steps=8)); print(robo.state(0));
if not robo.done: print('drop',robo.set_gripper(False,arm=0,steps=6))
print(robo.state(0))