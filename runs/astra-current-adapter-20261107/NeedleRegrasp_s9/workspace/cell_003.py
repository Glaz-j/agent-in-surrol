g1=np.array(robo.state(1).grasp_point); hover=g1.copy(); hover[2]+=.16*u
print('hover',robo.move_to(hover.tolist(),1,arm=1,target_pitch=pitch,step_clip=.5*u,max_steps=5))
print('descend',robo.move_to(g1.tolist(),1,arm=1,target_pitch=pitch,step_clip=.3*u,max_steps=4))
print('close',robo.set_gripper(True,arm=1,steps=4))
print('release giver',robo.set_gripper(False,arm=0,steps=2))
print(robo.state(1))