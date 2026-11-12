target = robo.state(1).place_point
print('Deliver with arm 1', target)
print(robo.move_to(target, -1, arm=1, step_clip=min(0.01 * robo.world_scale, 0.5 * u * 1.3), max_steps=12))
print(robo.state(1))