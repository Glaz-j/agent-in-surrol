print(robo.move_to(g.tolist(), gripper=1, target_yaw=s.object_yaw, step_clip=0.3*u, max_steps=11))
print(robo.set_gripper(True, steps=4))
print(robo.state())