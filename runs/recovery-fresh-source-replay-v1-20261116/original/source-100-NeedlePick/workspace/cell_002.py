print('descend', robo.move_to(g.tolist(), gripper=1, target_yaw=yaw, step_clip=.3*u, max_steps=12))
print('close', robo.set_gripper(True, steps=4))
print('lift', robo.move_to((g+[0,0,3.5*u]).tolist(), gripper=-1, max_steps=12))
print(robo.state())