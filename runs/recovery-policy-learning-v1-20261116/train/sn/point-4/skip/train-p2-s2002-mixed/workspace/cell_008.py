print(pl_move(handoff1.tolist(), -1, arm=1, step_clip=0.035, max_steps=8))
print(pl_observe(0))
print(pl_observe(1))

def pl_monitor(state, previous, result, target, gripper, arm, yaw, pitch, tol, speed, cap, budget):
    return bool(False)

def pl_repair(state, previous, result, target, gripper, arm, yaw, pitch, tol, speed, cap, budget):
    return result
ev_snapshot(4)