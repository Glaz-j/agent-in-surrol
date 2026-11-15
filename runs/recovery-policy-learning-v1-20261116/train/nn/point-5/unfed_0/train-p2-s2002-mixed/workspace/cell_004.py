print(pl_move(g1.tolist(), 1, arm=1, target_yaw=yaw1, step_clip=0.025, max_steps=5))

def pl_monitor(state, previous, result, target, gripper, arm, yaw, pitch, tol, speed, cap, budget):
    return bool(False)

def pl_repair(state, previous, result, target, gripper, arm, yaw, pitch, tol, speed, cap, budget):
    return result
ev_snapshot(2)