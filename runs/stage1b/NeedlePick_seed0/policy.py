import math


def run(robo):
    s = robo.state()
    u = 0.01 * s.world_scale

    def log(msg):
        print("[needlepick] " + msg)

    def safe_state():
        return robo.state()

    def finished(st):
        return bool(getattr(st, "terminated", False) or getattr(st, "success", False))

    if s.grasp_point is None:
        # Pure reach fallback
        tgt = list(s.desired_goal)
        try:
            robo.move_to([tgt[0], tgt[1], tgt[2] + 2.5 * u], gripper=1.0,
                         target_yaw=s.object_yaw, step_clip=0.8 * u)
            robo.move_to(tgt, gripper=1.0, target_yaw=s.object_yaw,
                         step_clip=0.3 * u)
        except BaseException:
            return
        return

    g = list(s.grasp_point)
    yaw = s.object_yaw if s.object_yaw is not None else None
    log("start tip=%s grasp=%s goal=%s yaw=%s steps_left=%d" % (
        s.tip_pos, tuple(g), tuple(s.desired_goal), yaw, s.steps_left))

    def attempt(offset=0.0):
        st = safe_state()
        if finished(st) or st.steps_left <= 2:
            return False
        gg = list(st.grasp_point) if st.grasp_point is not None else g
        y = st.object_yaw if st.object_yaw is not None else yaw
        # hover + turn
        try:
            robo.move_to([gg[0], gg[1], gg[2] + (2.5 + offset) * u], gripper=1.0,
                         target_yaw=y, step_clip=0.8 * u)
        except BaseException:
            return False
        if finished(safe_state()):
            return True
        # slow descent
        try:
            robo.move_to([gg[0], gg[1], gg[2]], gripper=1.0,
                         target_yaw=y, step_clip=0.3 * u)
        except BaseException:
            return True
        if finished(safe_state()):
            return True
        # close
        try:
            grip = robo.set_gripper(True, steps=4)
        except BaseException:
            return True
        log("closed jaws_blocked=%s final=%.3f" % (
            getattr(grip, "jaws_blocked", None),
            getattr(grip, "jaw_opening_final", -1.0)))
        if finished(safe_state()):
            return True
        # lift
        try:
            robo.move_to([gg[0], gg[1], gg[2] + 3.5 * u], gripper=-1.0,
                         step_clip=0.4 * u)
        except BaseException:
            return True
        st2 = safe_state()
        log("after lift holding=%s step=%d steps_left=%d" % (
            st2.holding, st2.step, st2.steps_left))
        if finished(st2):
            return True
        if st2.holding:
            return True
        # release so we can retry
        try:
            robo.set_gripper(False, steps=3)
        except BaseException:
            return True
        return False

    ok = attempt(0.0)
    if not ok:
        st = safe_state()
        if not finished(st) and st.steps_left > 18:
            log("retry grasp")
            ok = attempt(1.5)

    if not ok:
        log("grasp failed, giving up")
        return

    st = safe_state()
    if finished(st):
        return

    # Transport: lift high, translate, descend, release
    dx, dy, dz = st.desired_goal
    high = max(st.grasp_point[2] + 3.5 * u, dz + 2.5 * u) if st.grasp_point else dz + 2.5 * u
    try:
        robo.move_to([st.tip_pos[0], st.tip_pos[1], high], gripper=-1.0,
                     step_clip=0.4 * u)
    except BaseException:
        return
    if finished(safe_state()):
        return
    try:
        robo.move_to([dx, dy, high], gripper=-1.0, step_clip=0.8 * u)
    except BaseException:
        return
    if finished(safe_state()):
        return
    try:
        robo.move_to([dx, dy, dz], gripper=-1.0, step_clip=0.4 * u)
    except BaseException:
        return
    if finished(safe_state()):
        return
    try:
        robo.set_gripper(False, steps=4)
    except BaseException:
        return
    st = safe_state()
    log("done step=%d success=%s goal_dist=%.4f" % (
        st.step, st.success, st.goal_dist))
