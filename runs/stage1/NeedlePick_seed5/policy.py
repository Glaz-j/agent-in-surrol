import math

def run(robo):
    st = robo.state()
    u = 0.01 * st.world_scale
    print("start tip", st.tip_pos, "grasp", st.grasp_point,
          "goal", st.desired_goal, "steps_left", st.steps_left)

    def safe_dist(a, b):
        return math.sqrt(sum((a[i]-b[i])**2 for i in range(3)))

    def do_move(target, gripper, step_clip=None, tol=None, max_steps=40,
                target_yaw=None, yaw_step_clip=None):
        if robo.done:
            return None
        kw = {}
        if step_clip is not None:
            kw['step_clip'] = step_clip
        if tol is not None:
            kw['tol'] = tol
        if target_yaw is not None:
            kw['target_yaw'] = target_yaw
        if yaw_step_clip is not None:
            kw['yaw_step_clip'] = yaw_step_clip
        try:
            return robo.move_to(list(target), gripper, max_steps=max_steps, **kw)
        except BaseException:
            raise

    # Reaching-only task
    if st.grasp_point is None:
        dg = st.desired_goal
        do_move([dg[0], dg[1], dg[2] + 2.0*u], 1.0, step_clip=0.8*u)
        do_move([dg[0], dg[1], dg[2]], 1.0, step_clip=0.3*u)
        return

    g = list(st.grasp_point)
    dg = list(st.desired_goal)
    oy = st.object_yaw if st.object_yaw is not None else st.tip_euler[2]

    # Align yaw if far off
    tyaw = st.tip_euler[2]
    dyaw = abs(((tyaw - oy + math.pi) % (2*math.pi)) - math.pi)
    if dyaw > 0.05:
        do_move(st.tip_pos, 1.0, target_yaw=oy, yaw_step_clip=math.pi/6,
                max_steps=10)

    def attempt_grasp():
        # Hover above grasp point
        hover = [g[0], g[1], g[2] + 2.5*u]
        do_move(hover, 1.0, step_clip=0.8*u, target_yaw=oy, max_steps=15)
        if robo.done:
            return False
        # Slow descent
        do_move(g, 1.0, step_clip=0.3*u, tol=0.5*u, max_steps=12,
                target_yaw=oy)
        if robo.done:
            return False
        try:
            robo.set_gripper(True, steps=4)
        except BaseException:
            raise
        # Lift
        lift = [g[0], g[1], g[2] + 3.5*u]
        do_move(lift, -1.0, step_clip=0.4*u, max_steps=8)
        s = robo.state()
        return s.holding

    ok = attempt_grasp()
    st2 = robo.state()
    print("after attempt holding", st2.holding, "goal_dist", st2.goal_dist,
          "steps_left", st2.steps_left)

    if not st2.holding and st2.steps_left > 18:
        # Retry: open, re-hover, descend, close, lift
        print("retry grasp")
        try:
            robo.set_gripper(False, steps=3)
        except BaseException:
            raise
        ok = attempt_grasp()
        st2 = robo.state()
        print("after retry holding", st2.holding, "steps_left", st2.steps_left)

    if not st2.holding:
        print("grasp failed, giving up")
        return

    # Transport: high translate then descend
    high = g[2] + 3.5*u
    do_move([dg[0], dg[1], high], -1.0, step_clip=0.8*u, max_steps=15)
    if robo.done:
        return
    do_move([dg[0], dg[1], dg[2]], -1.0, step_clip=0.4*u, max_steps=10)
    if robo.done:
        return
    try:
        robo.set_gripper(False, steps=3)
    except BaseException:
        raise
    s = robo.state()
    print("done goal_dist", s.goal_dist, "success", s.success)
