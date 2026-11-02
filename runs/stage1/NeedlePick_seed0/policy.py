import math

def run(robo):
    try:
        st = robo.state()
    except Exception as e:
        print("state error", e)
        return

    u = 0.01 * st.world_scale
    g = st.grasp_point
    d = st.desired_goal
    yaw = st.object_yaw

    print("start tip", st.tip_pos, "grasp", g, "desired", d, "yaw", yaw, "steps_left", st.steps_left)

    if g is None:
        # pure reach
        try:
            robo.move_to(list(d), gripper=1.0, step_clip=0.8 * u, max_steps=30)
        except BaseException:
            return
        return

    gx, gy, gz = g
    dx, dy, dz = d

    def safe_move(xyz, gripper, **kw):
        try:
            return robo.move_to(xyz, gripper=gripper, **kw)
        except BaseException:
            return None

    def safe_grip(close, steps=4):
        try:
            return robo.set_gripper(close, steps=steps)
        except BaseException:
            return None

    def lift_and_check():
        r = safe_move([gx, gy, gz + 3.5 * u], -1.0, step_clip=0.4 * u, max_steps=20)
        try:
            return robo.state().holding
        except BaseException:
            return False

    def attempt():
        # hover
        safe_move([gx, gy, gz + 2.5 * u], 1.0,
                  target_yaw=yaw, step_clip=0.8 * u, max_steps=25)
        try:
            s = robo.state()
        except BaseException:
            return False
        if s.terminated:
            return True
        # slow descent
        safe_move([gx, gy, gz], 1.0,
                  target_yaw=yaw, step_clip=0.3 * u, max_steps=20,
                  tol=0.5 * u)
        try:
            s = robo.state()
        except BaseException:
            return False
        if s.terminated:
            return True
        gr = safe_grip(True, steps=4)
        if gr is None:
            return False
        if gr.terminated:
            return True
        ok = lift_and_check()
        return ok

    print("phase: attempt 1")
    holding = attempt()
    try:
        s = robo.state()
        if s.terminated:
            print("terminated after grasp")
            return
    except BaseException:
        return

    if not holding:
        # one retry if budget allows
        try:
            s = robo.state()
            left = s.steps_left
        except BaseException:
            return
        print("grasp missed, holding=False, steps_left", left)
        if left > 20:
            # reopen and retry
            safe_grip(False, steps=4)
            safe_move([gx, gy, gz + 2.5 * u], 1.0,
                      target_yaw=yaw, step_clip=0.8 * u, max_steps=15)
            safe_move([gx, gy, gz], 1.0,
                      target_yaw=yaw, step_clip=0.3 * u, max_steps=15,
                      tol=0.5 * u)
            gr = safe_grip(True, steps=4)
            if gr is not None and gr.terminated:
                return
            holding = lift_and_check()
        else:
            print("not enough budget to retry; returning")
            return

    if not holding:
        print("still not holding; abort")
        return

    print("holding object, transporting")
    high = gz + 3.5 * u
    safe_move([gx, gy, high], -1.0, step_clip=0.8 * u, max_steps=15)
    safe_move([dx, dy, high], -1.0, step_clip=0.8 * u, max_steps=25)
    safe_move([dx, dy, dz], -1.0, step_clip=0.4 * u, max_steps=20)
    safe_grip(False, steps=4)
    print("done")
