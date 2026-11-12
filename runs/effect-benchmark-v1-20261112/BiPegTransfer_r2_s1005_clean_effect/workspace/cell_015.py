p1 = robo.state(1).tip_pos
print(robo.move_to([p1[0], p1[1], 3.725], 1, arm=1, step_clip=0.04, max_steps=2))
p = robo.state(0).place_point