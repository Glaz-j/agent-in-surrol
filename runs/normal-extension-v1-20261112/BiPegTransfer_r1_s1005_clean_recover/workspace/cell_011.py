sg = robo.state(0)
receive = np.array(sg.grasp_point)
print(robo.move_to([receive[0], receive[1], 3.725], 1, arm=0, target_yaw=sg.object_yaw + math.pi, step_clip=0.05, max_steps=4))
print(robo.move_to(receive, 1, arm=0, step_clip=0.02, max_steps=4))