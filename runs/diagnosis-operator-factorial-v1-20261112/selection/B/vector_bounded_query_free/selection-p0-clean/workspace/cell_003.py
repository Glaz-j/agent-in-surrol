print(robo.move_to(goal.tolist(), gripper=-1, step_clip=0.4 * u, max_steps=max(5, min(40, 2 * 5)) if robo.n_arms == 1 else 5))
print(robo.state())