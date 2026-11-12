p1 = robo.state(1).tip_pos
print(robo.move_to([p1[0], p1[1], 3.725], 1, arm=1, step_clip=0.04, max_steps=2))
p = robo.state(0).place_point
print(robo.move_to([p[0], p[1], 3.69066], -1, arm=0, step_clip=0.035, max_steps=max(1, min(40, robo.state(arm=0).steps_left - 4, max(5, int(math.ceil(np.linalg.norm(np.asarray([p[0], p[1], 3.69066]) - np.asarray(robo.state(arm=0).tip_pos)) / 0.035)) + 2)))))
print(robo.state(0))
print(robo.set_gripper(False, arm=0, steps=max(1, min(6, robo.state(arm=0).steps_left))))
print(robo.state(0))