print(pl_move(goal.tolist(), gripper=-1, step_clip=0.4 * u, max_steps=5 + 3))
print(pl_observe())

def pl_monitor(state, previous, result, target, gripper, arm, yaw, pitch, tol, speed, cap, budget):
    return bool(False)

def pl_repair(state, previous, result, target, gripper, arm, yaw, pitch, tol, speed, cap, budget):
    return result
ev_snapshot(3)