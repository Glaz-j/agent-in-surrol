other=robo.state(1); print('donor retreat',robo.move_to([other.tip_pos[0],other.tip_pos[1],3.725],1,arm=1,step_clip=u,max_steps=2)); s=robo.state(0); p=s.place_point; print('deliver',robo.move_to([p[0],p[1],s.tip_pos[2]],-1,arm=0,step_clip=.7*u,max_steps=7)); print(robo.state(0));
if not robo.done: print('release',robo.set_gripper(False,arm=0,steps=6))
print(robo.state(0))