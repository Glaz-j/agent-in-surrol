print('transport', robo.move_to([p[0], p[1], g[2]+3.5*u], gripper=-1, step_clip=0.8*u, max_steps=6))
if not robo.done:
    print('goal', robo.move_to(p, gripper=-1, max_steps=6))
print(robo.state())