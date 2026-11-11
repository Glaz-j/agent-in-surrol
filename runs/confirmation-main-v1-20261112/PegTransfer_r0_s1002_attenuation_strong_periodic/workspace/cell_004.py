if not s.terminated and (not s.truncated):
    print(robo.move_to(g, gripper=-1, step_clip=0.3 * u, max_steps=5))