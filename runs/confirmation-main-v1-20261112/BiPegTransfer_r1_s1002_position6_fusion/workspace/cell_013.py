sg = robo.state(0)
receive = np.array(sg.grasp_point)
print(robo.move_to([receive[0], receive[1], 3.725], 1, arm=0, target_yaw=sg.object_yaw + math.pi, step_clip=min(0.01 * robo.world_scale, 0.05 * 1.3), max_steps=4))
print(robo.move_to(receive, 1, arm=0, step_clip=min(0.01 * robo.world_scale, 0.02 * 1.3), max_steps=4))