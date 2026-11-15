print(pl_grip(True, steps=4))
print(pl_move([g[0], g[1], g[2] + 3.5 * u], gripper=-1, max_steps=12))
print(pl_observe())

def pl_monitor(state, previous, result, target, gripper, arm, yaw, pitch, tol, speed, cap, budget):
    return bool(False)

def pl_repair(state, previous, result, target, gripper, arm, yaw, pitch, tol, speed, cap, budget):
    return result
ev_snapshot(2)