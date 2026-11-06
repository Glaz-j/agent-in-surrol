g=np.array(robo.state(1).grasp_point); hover=g.copy(); hover[2]+=.16*u
print('approach above',robo.move_to(hover.tolist(),1,arm=1,target_pitch=-math.pi/6,step_clip=.5*u,max_steps=5))
print('descend',robo.move_to(g.tolist(),1,arm=1,step_clip=.3*u,max_steps=4))
print('new jaw close',robo.set_gripper(True,arm=1,steps=4))
print('old jaw open',robo.set_gripper(False,arm=0,steps=2))
print(robo.state(1))