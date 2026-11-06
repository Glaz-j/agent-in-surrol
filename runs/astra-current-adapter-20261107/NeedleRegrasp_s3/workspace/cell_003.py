q=np.array(robo.state(1).grasp_point); q[0]+=.0008*robo.world_scale
print(robo.move_to(q.tolist(),1,arm=1,step_clip=.3*u,max_steps=4))
print(robo.set_gripper(True,arm=1,steps=4))
print(robo.set_gripper(False,arm=0,steps=2))
print(robo.state(1))