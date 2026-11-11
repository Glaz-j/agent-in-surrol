print(robo.set_gripper(False,arm=1,steps=1))
p0=list(robo.state(0).tip_pos); p1=list(robo.state(1).tip_pos); p1[2]=3.725
print(robo.move_to_both(p0,-1,p1,1,step_clip=.05,max_steps=1)); print(robo.state(0))