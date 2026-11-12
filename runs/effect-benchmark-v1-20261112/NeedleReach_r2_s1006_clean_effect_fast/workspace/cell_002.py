print(robo.move_to(g.tolist(), gripper=1, step_clip=min(0.01 * robo.world_scale, 0.4 * u * 1.3), max_steps=8))
print(robo.state())