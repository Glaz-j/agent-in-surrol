print('Descend:', robo.move_to(g.tolist(), gripper=1, target_yaw=s.object_yaw, step_clip=min(0.01 * robo.world_scale, 0.3 * u * 1.3), max_steps=12))
print('Close:', robo.set_gripper(True, steps=4))