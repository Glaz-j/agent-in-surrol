hover=g.copy(); hover[2]+=2*u
print(robo.move_to(hover.tolist(), gripper=1, target_yaw=yaw+math.pi, step_clip=u, max_steps=14))
print(robo.state())