print(robo.move_to(goal.tolist(), gripper=-1, step_clip=0.4 * u, max_steps=max(1, min(40, robo.state().steps_left)) if robo.n_arms == 1 and robo.state().holding else 5))
print(robo.state())