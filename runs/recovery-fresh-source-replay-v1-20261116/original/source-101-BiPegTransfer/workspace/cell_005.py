handoff=np.array(robo.state(0).grasp_point)
hov=handoff.copy();hov[2]=3.725
print('correct hover',robo.move_to(hov.tolist(),1,arm=0,step_clip=.05,max_steps=2))
print('receive descend',robo.move_to(handoff.tolist(),1,arm=0,step_clip=.02,max_steps=3))
print('receive close',robo.set_gripper(True,arm=0,steps=3))
print('donor open',robo.set_gripper(False,arm=1,steps=2))
print(robo.state(0));print(robo.state(1))