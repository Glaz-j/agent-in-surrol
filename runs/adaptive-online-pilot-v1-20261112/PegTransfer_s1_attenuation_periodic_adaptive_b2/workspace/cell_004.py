s = robo.state()
# Carry at the already established clearance height, reserving settling steps.
target = [s.place_point[0], s.place_point[1], s.tip_pos[2]]
print('Transport:', robo.move_to(target, gripper=-1, step_clip=0.01*s.world_scale, max_steps=11))
print(robo.state())