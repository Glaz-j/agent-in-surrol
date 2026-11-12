print(robo.move_to(g.tolist(), gripper=1, target_yaw=s.object_yaw, step_clip=0.3 * u, max_steps=12))
print(robo.set_gripper(True, steps=4))
print(robo.move_to([g[0], g[1], g[2] + 3.5 * u], gripper=-1, max_steps=12))
print(robo.state())