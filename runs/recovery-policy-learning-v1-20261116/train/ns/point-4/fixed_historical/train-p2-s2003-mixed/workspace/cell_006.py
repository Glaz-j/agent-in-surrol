print(pl_grip(True, arm=1, steps=3))
print(pl_move([g1[0], g1[1], high], -1, arm=1, step_clip=0.025, max_steps=7))
print(pl_observe(1))

def pl_monitor(state, previous, result, target, gripper, arm, yaw, pitch, tol, speed, cap, budget):
    return bool(False)

def pl_repair(state, previous, result, target, gripper, arm, yaw, pitch, tol, speed, cap, budget):
    return result
ev_snapshot(3)