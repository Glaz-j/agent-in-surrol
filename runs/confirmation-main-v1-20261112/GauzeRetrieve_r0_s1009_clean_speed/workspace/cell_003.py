print('Transport', robo.move_to([dest[0], dest[1], high], gripper=-1, step_clip=min(0.01 * robo.world_scale, 0.8 * u * 1.3), max_steps=10))
if not robo.done:
    print('Goal', robo.move_to(dest.tolist(), gripper=-1, step_clip=min(0.01 * robo.world_scale, 0.4 * u * 1.3), max_steps=8))
print(robo.state())