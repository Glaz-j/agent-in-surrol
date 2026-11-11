print('Descend', robo.move_to(g, gripper=1, step_clip=min(0.01 * robo.world_scale, 0.3 * u * 1.3), max_steps=10))
print('Close', robo.set_gripper(True, steps=4))
print('Lift', robo.move_to(g + [0, 0, 3.5 * u], gripper=-1, max_steps=11, step_clip=min(0.01 * robo.world_scale, 0.004 * robo.world_scale * 1.3)))
print(robo.state())