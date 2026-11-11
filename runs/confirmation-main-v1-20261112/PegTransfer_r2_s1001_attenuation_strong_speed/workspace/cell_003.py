print('Transport', robo.move_to([p[0], p[1], high], gripper=-1, step_clip=min(0.01 * robo.world_scale, 0.8 * u * 1.3), max_steps=10))
if not robo.done:
    print('Release onto peg', robo.set_gripper(False, steps=6))
print(robo.state())