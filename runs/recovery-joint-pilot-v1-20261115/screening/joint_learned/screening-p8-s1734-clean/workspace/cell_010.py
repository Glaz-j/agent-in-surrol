handoff = np.array(pl_observe(0).grasp_point)
print(pl_move([handoff[0], handoff[1], 3.725], 1, arm=0, target_yaw=pl_observe(0).object_yaw + math.pi, step_clip=0.05, max_steps=3))
print(pl_move(handoff, 1, arm=0, step_clip=0.02, max_steps=3))
ev_snapshot(5)