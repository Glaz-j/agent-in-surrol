handoff = np.array(robo.state(0).grasp_point)
print(robo.move_to([handoff[0], handoff[1], 3.725], 1, arm=0, target_yaw=robo.state(0).object_yaw + math.pi, step_clip=min(0.01 * robo.world_scale, 0.05 * 1.3), max_steps=3))
print(robo.move_to(handoff, 1, arm=0, step_clip=min(0.01 * robo.world_scale, 0.02 * 1.3), max_steps=3))