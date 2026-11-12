print('transport', robo.move_to([place[0], place[1], high], -1, step_clip=min(0.01 * robo.world_scale, 0.045 * 1.3), max_steps=11))
print(robo.state())