print('old jaw release',robo.set_gripper(False,arm=0,steps=2))
r0=np.array(robo.state(0).tip_pos); r0[0]-=0.10
print('old arm retreat',robo.move_to(r0.tolist(),1,arm=0,step_clip=0.025,max_steps=5))
print(robo.state(0)); print(robo.state(1))