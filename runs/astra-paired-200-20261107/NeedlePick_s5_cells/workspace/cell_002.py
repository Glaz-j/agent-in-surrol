print(robo.move_to(g.tolist(), gripper=1, target_yaw=yaw, step_clip=.3*u, max_steps=12))
print(robo.set_gripper(True, steps=4))
print(robo.state())