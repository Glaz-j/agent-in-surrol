print('release old jaw',robo.set_gripper(False,arm=0,steps=2))
r0=np.array(robo.state(0).tip_pos); r0[0]-=.06
print('old arm retreat -x',robo.move_to(r0.tolist(),1,arm=0,step_clip=.5*u,max_steps=4))
print(robo.state(0));print(robo.state(1))