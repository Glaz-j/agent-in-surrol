import math

def run(robo):
    st = robo.state()
    u = 0.01 * st.world_scale
    print("start step=%d steps_left=%d tip=%s" % (st.step, st.steps_left, st.tip_pos))

    g = st.grasp_point
    if g is None:
        # pure reach
        robo.move_to(list(st.desired_goal), gripper=1.0, step_clip=0.8 * u)
        return

    dg = st.desired_goal
    obj_yaw = st.object_yaw if st.object_yaw is not None else st.tip_euler[2]

    def budget_ok():
        return robo.state().steps_left

    # Phase 1: hover above grasp point
    hover = [g[0], g[1], g[2] + 2.5 * u]
    print("hover", hover)
    robo.move_to(hover, gripper=1.0, target_yaw=obj_yaw, step_clip=0.8 * u, max_steps=10)

    # Phase 2: slow descent to grasp point
    print("descend to", g)
    robo.move_to([g[0], g[1], g[2]], gripper=1.0, step_clip=0.3 * u, max_steps=8)

    # Phase 3: close jaws
    grip = robo.set_gripper(True, steps=4)
    print("close jaws start=%.3f final=%.3f blocked=%s" %
          (grip.jaw_opening_start, grip.jaw_opening_final, grip.jaws_blocked))

    # Phase 4: lift
    high_g = g[2] + 3.5 * u
    lift = [g[0], g[1], high_g]
    print("lift", lift)
    robo.move_to(lift, gripper=-1.0, max_steps=6, step_clip=0.4 * u)

    holding = robo.state().holding
    print("holding after lift:", holding)

    if not holding:
        # One retry: reopen, descend, close, lift
        print("retry grasp")
        robo.move_to([g[0], g[1], g[2] + 2.0 * u], gripper=1.0, step_clip=0.8 * u, max_steps=6)
        robo.move_to([g[0], g[1], g[2]], gripper=1.0, step_clip=0.3 * u, max_steps=6)
        robo.set_gripper(True, steps=4)
        robo.move_to(lift, gripper=-1.0, max_steps=6, step_clip=0.4 * u)
        holding = robo.state().holding
        print("holding after retry:", holding)
        if not holding:
            return

    if robo.done:
        return

    # Phase 5: translate high to above goal
    high_d = dg[2] + 3.5 * u
    print("translate to", [dg[0], dg[1], high_d])
    robo.move_to([dg[0], dg[1], high_d], gripper=-1.0, step_clip=0.8 * u, max_steps=12)

    if robo.done:
        return

    # Phase 6: descend to goal
    print("descend to goal", list(dg))
    robo.move_to([dg[0], dg[1], dg[2]], gripper=-1.0, step_clip=0.4 * u, max_steps=8)

    if robo.done:
        return

    # Phase 7: release
    print("release")
    try:
        robo.set_gripper(False, steps=4)
    except BaseException:
        return
    print("done step=%d" % robo.state().step)
