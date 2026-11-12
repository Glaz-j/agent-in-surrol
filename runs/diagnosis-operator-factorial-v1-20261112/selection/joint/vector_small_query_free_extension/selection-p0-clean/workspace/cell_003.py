print(robo.move_to(goal.tolist(), gripper=-1, step_clip=0.4 * u, max_steps=max(1, min(40, 5 + 4)) if robo.n_arms == 1 and 5 < 40 else 5))
print(robo.state())