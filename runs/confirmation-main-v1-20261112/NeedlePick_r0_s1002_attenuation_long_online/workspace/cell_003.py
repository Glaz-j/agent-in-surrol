print('Retry opposite equivalent jaw alignment', robo.move_to(g.tolist(), gripper=1, target_yaw=yaw+math.pi, step_clip=u, max_steps=7))
print(robo.state())