if not robo.done:
    print('Goal', robo.move_to(dest.tolist(), gripper=-1, step_clip=0.4 * u, max_steps=8))