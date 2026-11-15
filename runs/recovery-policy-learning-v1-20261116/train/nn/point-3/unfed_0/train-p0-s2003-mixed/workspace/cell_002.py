s = pl_observe()
print(s)
u = 0.01 * s.world_scale
g = np.array(s.grasp_point)
goal = np.array(s.desired_goal)
print('Plan: hover and align ~8 steps, descend ~9, close 4, lift ~9, goal ~3; total ~33.')
print(pl_move([g[0], g[1], g[2] + 2.5 * u], gripper=1, target_yaw=s.object_yaw, step_clip=1.0 * u, max_steps=12))

def pl_monitor(state, previous, result, target, gripper, arm, yaw, pitch, tol, speed, cap, budget):
    return bool(False)

def pl_repair(state, previous, result, target, gripper, arm, yaw, pitch, tol, speed, cap, budget):
    return result
ev_snapshot(0)