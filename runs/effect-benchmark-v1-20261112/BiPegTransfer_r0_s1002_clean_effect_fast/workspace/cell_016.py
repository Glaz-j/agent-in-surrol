r1 = robo.state(1)
print(robo.move_to([r1.tip_pos[0], r1.tip_pos[1], 3.725], 1, arm=1, step_clip=min(0.01 * robo.world_scale, 0.05 * 1.3), max_steps=2))
s = robo.state(0)
dest = s.place_point