def transfer_move(p, grip, arm, speed, count, yaw=None, tolerance=None):
    if not active_transfer():
        return None
    n = min(count, robo.state(0).steps_left)
    if n < 1:
        return None
    r = robo.move_to(list(p), grip, arm=arm, target_yaw=yaw, step_clip=speed, max_steps=n, tol=tolerance)
    print('move', arm, r)
    return r