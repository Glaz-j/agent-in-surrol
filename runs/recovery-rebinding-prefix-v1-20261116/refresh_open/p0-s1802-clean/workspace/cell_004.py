if pl_clock[0] >= 6:
    if False:
        s = pl_observe()
        u = 0.01 * s.world_scale
        goal = np.array(s.desired_goal)
print(pl_move(goal.tolist(), gripper=-1, step_clip=0.4 * u, max_steps=5))
print(pl_observe())