print(robo.move_to(g.tolist(), gripper=1, step_clip=0.4*u, max_steps=10))
print(robo.state())