def transfer_pair(p0, q0, p1, q1, speed, count, yaw0=None, yaw1=None):
    if not active_transfer():
        return None
    n = min(count, robo.state(0).steps_left)
    if n < 1:
        return None
    r = robo.move_to_both(list(p0), q0, list(p1), q1, target_angle0=yaw0, target_angle1=yaw1, step_clip=speed, max_steps=n, tol=0.0004 * robo.world_scale)
    print('paired motion', r)
    return r