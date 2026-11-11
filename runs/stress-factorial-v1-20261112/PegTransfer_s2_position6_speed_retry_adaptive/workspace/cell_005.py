p = robo.state().place_point
print(robo.move_to([p[0], p[1], high], gripper=-1, step_clip=min(0.01 * robo.world_scale, 0.8 * u * 1.3), max_steps=9))