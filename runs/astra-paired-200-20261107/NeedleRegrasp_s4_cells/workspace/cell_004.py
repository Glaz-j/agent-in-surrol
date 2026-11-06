print(robo.set_gripper(False,arm=0,steps=1))
a0=np.array(robo.state(0).tip_pos)
a0[0]-=.08
print(robo.move_to(a0.tolist(),1,arm=0,step_clip=.025,max_steps=5))
print(robo.state(0)); print(robo.state(1))