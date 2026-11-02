def run(robo):
    s = robo.state()
    u = 0.01 * s.world_scale
    print("start step", s.step, "steps_left", s.steps_left,
          "tip", s.tip_pos, "grasp", s.grasp_point, "goal", s.desired_goal)

    # ---------- pure reach task ----------
    if s.grasp_point is None:
        dg = s.desired_goal
        robo.move_to([dg[0], dg[1], dg[2] + 2.5 * u], gripper=1.0,
                     step_clip=0.8 * u)
        robo.move_to([dg[0], dg[1], dg[2]], gripper=1.0, step_clip=0.4 * u)
        return

    g = list(s.grasp_point)
    dg = list(s.desired_goal)
    yaw = s.object_yaw

    # ---------- phase 1: hover + turn ----------
    hover = [g[0], g[1], g[2] + 2.5 * u]
    m = robo.move_to(hover, gripper=1.0, target_yaw=yaw, step_clip=0.8 * u)
    print("hover reached", m.reached, "yaw_reached", m.yaw_reached,
          "steps", m.steps_used, "left", robo.state().steps_left)
    if robo.done:
        return

    # ---------- phase 2: slow descent ----------
    m = robo.move_to(g, gripper=1.0, target_yaw=yaw, step_clip=0.3 * u)
    print("descent reached", m.reached, "dist", round(m.final_dist, 4),
          "left", robo.state().steps_left)
    if robo.done:
        return

    # ---------- phase 3: close ----------
    gr = robo.set_gripper(True, steps=4)
    print("close jaw", round(gr.jaw_opening_final, 3),
          "blocked", gr.jaws_blocked, "left", robo.state().steps_left)
    if robo.done:
        return

    # ---------- phase 4: lift & verify ----------
    high = g[2] + 3.5 * u
    robo.move_to([g[0], g[1], high], gripper=-1.0)
    s2 = robo.state()
    print("lift holding", s2.holding, "left", s2.steps_left)
    if robo.done:
        return

    if not s2.holding:
        # one retry if budget allows
        if s2.steps_left < 20:
            print("grasp missed, insufficient budget for retry")
            return
        print("retrying grasp")
        robo.set_gripper(False, steps=3)
        if robo.done:
            return
        s3 = robo.state()
        g = list(s3.grasp_point)
        yaw = s3.object_yaw
        hover = [g[0], g[1], g[2] + 2.5 * u]
        robo.move_to(hover, gripper=1.0, target_yaw=yaw, step_clip=0.8 * u)
        if robo.done:
            return
        robo.move_to(g, gripper=1.0, target_yaw=yaw, step_clip=0.3 * u)
        if robo.done:
            return
        robo.set_gripper(True, steps=4)
        if robo.done:
            return
        high = g[2] + 3.5 * u
        robo.move_to([g[0], g[1], high], gripper=-1.0)
        s2 = robo.state()
        print("retry holding", s2.holding, "left", s2.steps_left)
        if robo.done:
            return
        if not s2.holding:
            print("retry also failed")
            return

    # ---------- phase 5: translate high ----------
    robo.move_to([dg[0], dg[1], high], gripper=-1.0, step_clip=0.8 * u)
    if robo.done:
        return
    print("translated left", robo.state().steps_left)

    # ---------- phase 6: descend ----------
    robo.move_to([dg[0], dg[1], dg[2]], gripper=-1.0, step_clip=0.4 * u)
    if robo.done:
        return
    print("descended left", robo.state().steps_left)

    # ---------- phase 7: release ----------
    robo.set_gripper(False, steps=4)
    print("released, done", robo.done)
