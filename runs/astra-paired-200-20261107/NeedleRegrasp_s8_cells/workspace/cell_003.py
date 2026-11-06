g1=np.array(robo.state(1).grasp_point)
h1=g1.copy(); h1[2]+=.16*u
print(robo.move_to(h1.tolist(),1,arm=1,target_pitch=-math.pi/6,step_clip=.5*u,max_steps=3))
print(robo.move_to(g1.tolist(),1,arm=1,target_pitch=-math.pi/6,step_clip=.4*u,max_steps=3))
print(robo.set_gripper(True,arm=1,steps=3))
print(robo.state(1))