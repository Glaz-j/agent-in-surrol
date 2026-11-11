print('Descend:', robo.move_to(g.tolist(), gripper=1, target_yaw=s.object_yaw, step_clip=min(0.01 * robo.world_scale, 0.3 * u * 1.15), max_steps=12))
print('Close:', robo.set_gripper(True, steps=4))
print('Lift:', robo.move_to([g[0], g[1], high], gripper=-1, max_steps=12, step_clip=min(0.01 * robo.world_scale, 0.004 * robo.world_scale * 1.15)))
print(robo.state())