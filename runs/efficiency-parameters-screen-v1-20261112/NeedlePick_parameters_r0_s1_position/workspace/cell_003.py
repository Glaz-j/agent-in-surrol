print('Transport:', robo.move_to([goal[0], goal[1], high], gripper=-1, step_clip=min(0.01 * robo.world_scale, 0.8 * u * 1.15), max_steps=6))
print(robo.state())