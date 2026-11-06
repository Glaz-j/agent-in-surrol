p1=np.array(robo.state(1).grasp_point)
print(robo.move_to(p1.tolist(),1,arm=1,target_pitch=-math.pi/6,step_clip=.3*u,max_steps=4))
print(robo.set_gripper(True,arm=1,steps=4))
print(robo.state(1))