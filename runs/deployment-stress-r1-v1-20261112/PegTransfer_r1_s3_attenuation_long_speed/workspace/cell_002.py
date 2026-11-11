print('descend', robo.move_to(g.tolist(), 1, target_yaw=yaw, step_clip=min(0.01 * robo.world_scale, 0.3 * u * 1.3), max_steps=10))
print('close', robo.set_gripper(True, steps=4))
print('lift', robo.move_to([g[0], g[1], high], -1, max_steps=10, step_clip=min(0.01 * robo.world_scale, 0.004 * robo.world_scale * 1.3)))
print(robo.state())