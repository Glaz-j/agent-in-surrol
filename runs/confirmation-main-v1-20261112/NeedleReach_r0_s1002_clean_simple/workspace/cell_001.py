s = robo.state()
print(s)
print(robo.move_to(s.desired_goal, gripper=1.0, step_clip=min(0.01 * robo.world_scale, 0.05 * 1.3), max_steps=15))
print(robo.state())