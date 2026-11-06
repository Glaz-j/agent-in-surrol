print(robo.set_gripper(False,arm=0,steps=2))
p0=np.array(robo.state(0).tip_pos); p0[0]-=.075
print(robo.move_to(p0.tolist(),1,arm=0,step_clip=.025,max_steps=4))
print(robo.state(0)); print(robo.state(1))