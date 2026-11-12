print('Transport', robo.move_to([goal[0], goal[1], g[2] + 3.5 * u], gripper=-1, step_clip=min(0.01 * robo.world_scale, 0.8 * u * 1.3), max_steps=10))
if not robo.done:
    print('Goal', robo.move_to(goal, gripper=-1, step_clip=min(0.01 * robo.world_scale, 0.4 * u * 1.3), max_steps=6))
print(robo.state())