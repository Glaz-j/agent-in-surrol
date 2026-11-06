r=robo.state(1); print('retreat',robo.move_to([r.tip_pos[0],r.tip_pos[1],3.723],1,arm=1,step_clip=.035,max_steps=3))
p=robo.state(0).place_point
print('deliver',robo.move_to([p[0],p[1],g0[2]],-1,arm=0,step_clip=.035,max_steps=5))
if not robo.done: print('drop',robo.set_gripper(False,arm=0,steps=6))
print(robo.state(0))