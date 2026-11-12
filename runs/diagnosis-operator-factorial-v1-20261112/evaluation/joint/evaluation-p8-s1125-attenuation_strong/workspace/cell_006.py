r1 = robo.state(1)
print(robo.move_to([r1.tip_pos[0], r1.tip_pos[1], 3.725], 1, arm=1, step_clip=0.05, max_steps=2))
s = robo.state(0)
dest = s.place_point
print(robo.move_to([dest[0], dest[1], s.tip_pos[2]], -1, arm=0, step_clip=0.035, max_steps=max(1, min(40, robo.state(arm=0).steps_left - 4, max(7, int(math.ceil(np.linalg.norm(np.asarray([dest[0], dest[1], s.tip_pos[2]]) - np.asarray(robo.state(arm=0).tip_pos)) / 0.035)) + 2)))))
print(robo.state(0))