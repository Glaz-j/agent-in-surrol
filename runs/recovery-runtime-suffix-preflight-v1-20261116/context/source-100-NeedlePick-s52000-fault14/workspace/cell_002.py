s = pl_observe()
print(s)
u = 0.01 * s.world_scale
g = np.array(s.grasp_point)
goal = np.array(s.place_point)
yaw = s.object_yaw
print(pl_move((g + [0, 0, 2.5 * u]).tolist(), gripper=1, target_yaw=yaw, step_clip=0.8 * u, max_steps=10, continuation=(True, ((1, 0, 1, None, 12, False), (3, 0, -1, None, 4, False), (1, 0, -1, None, 12, False), (0, 0, None, None, None, False), (1, 0, -1, None, 6, False), (0, 0, None, None, None, False)))))