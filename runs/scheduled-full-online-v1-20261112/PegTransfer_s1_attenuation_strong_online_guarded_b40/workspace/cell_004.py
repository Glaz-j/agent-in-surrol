s = robo.state()
target = [s.place_point[0], s.place_point[1], s.tip_pos[2]]
print('transport', robo.move_to(target, gripper=-1, step_clip=0.04, max_steps=13))
print(robo.state())