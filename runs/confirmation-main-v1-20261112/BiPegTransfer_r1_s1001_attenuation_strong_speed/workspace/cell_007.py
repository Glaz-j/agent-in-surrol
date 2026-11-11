sp = robo.state(0)
place = np.array(sp.place_point)
print(robo.move_to([place[0], place[1], sp.tip_pos[2]], -1, arm=0, step_clip=min(0.01 * robo.world_scale, 0.035 * 1.3), max_steps=11))
print(robo.state(0))