p = pl_observe().place_point
print(pl_move([p[0], p[1], high], gripper=-1, step_clip=0.8 * u, max_steps=9 + 3))

def pl_monitor(state, previous, result, target, gripper, arm, yaw, pitch, tol, speed, cap, budget):
    return bool(False)

def pl_repair(state, previous, result, target, gripper, arm, yaw, pitch, tol, speed, cap, budget):
    return result
ev_snapshot(3)