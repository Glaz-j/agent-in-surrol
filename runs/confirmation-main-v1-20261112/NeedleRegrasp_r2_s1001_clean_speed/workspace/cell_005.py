place = robo.state(1).place_point
print(robo.move_to(list(place), -1, arm=1, step_clip=min(0.01 * robo.world_scale, 0.5 * u * 1.3), max_steps=12))
print(robo.state(1))