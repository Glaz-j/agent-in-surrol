live = pl_observe(0)
grab0 = np.array(live.grasp_point)
print(pl_move([grab0[0], grab0[1], 3.725], 1, arm=0, target_yaw=live.object_yaw + math.pi, step_clip=0.05, max_steps=3))
ev_snapshot(5)