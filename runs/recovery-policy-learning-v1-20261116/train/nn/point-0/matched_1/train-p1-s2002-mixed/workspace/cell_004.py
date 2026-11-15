print(pl_move(g.tolist(), gripper=1, target_yaw=yaw, step_clip=0.4 * u, max_steps=10))

def pl_monitor(state, previous, result, target, gripper, arm, yaw, pitch, tol, speed, cap, budget):
    return bool(False)

def pl_repair(state, previous, result, target, gripper, arm, yaw, pitch, tol, speed, cap, budget):
    return result
ev_snapshot(1)