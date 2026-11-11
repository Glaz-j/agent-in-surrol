s=robo.state(0); gp=np.array(s.grasp_point); hover=gp.copy(); hover[2]=3.72
print('align hover',robo.move_to(hover,1,arm=0,step_clip=.05,max_steps=2))
print('grasp approach',robo.move_to(gp,1,arm=0,step_clip=.025,max_steps=2))
print('new jaw closes',robo.set_gripper(True,arm=0,steps=2))
print('old jaw opens',robo.set_gripper(False,arm=1,steps=1))
print(robo.state(0)); print(robo.state(1))