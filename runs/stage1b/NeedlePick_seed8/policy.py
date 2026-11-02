import math


def run(robo):
    def st():
        return robo.state()

    s = st()
    u = 0.01 * s.world_scale
    print("start: step=%d left=%d tip=%s" % (s.step, s.steps_left, s.tip_pos))

    terminated = lambda: s.terminated

    # -------- pure reach task (no movable object) --------
    if s.grasp_point is None:
        goal = s.desired_goal
        robo.move_to([goal[0], goal[1], goal[2] + 2.5 * u], gripper=1.0,
                     step_clip=0.8 * u)
        robo.move_to(list(goal), gripper=1.0, step_clip=0.3 * u)
        print("reach done: dist=%s" % (st().goal_dist,))
        return

    # -------- pick & place task --------
    grasp = list(s.grasp_point)
    obj_yaw = s.object_yaw
    desired = list(s.desired_goal)

    # ---- phase 1: hover above grasp point and align yaw ----
    hover = [grasp[0], grasp[1], grasp[2] + 2.5 * u]
    m = robo.move_to(hover, gripper=1.0, target_yaw=obj_yaw, step_clip=0.8 * u)
    print("hover: reached=%s yaw_ok=%s steps=%d" % (m.reached, m.yaw_reached, m.steps_used))

    # ---- phase 2: slow descent onto grasp point ----
    m = robo.move_to(grasp, gripper=1.0, target_yaw=obj_yaw, step_clip=0.3 * u)
    print("descend: reached=%s dist=%.4f steps=%d" % (m.reached, m.final_dist, m.steps_used))

    # ---- phase 3: close jaws ----
    g = robo.set_gripper(True, steps=5)
    print("close: blocked=%s jaw=%.3f" % (g.jaws_blocked, g.jaw_opening_final))

    # ---- phase 4: lift to latch grasp constraint ----
    lift = [grasp[0], grasp[1], grasp[2] + 3.5 * u]
    robo.move_to(lift, gripper=-1.0)
    s = st()
    print("lift: holding=%s step=%d left=%d" % (s.holding, s.step, s.steps_left))

    # ---- retry once if grasp missed ----
    if not s.holding and s.steps_left > 12:
        print("retrying grasp")
        robo.set_gripper(False, steps=4)
        g = list(s.grasp_point)
        oy = s.object_yaw
        robo.move_to([g[0], g[1], g[2] + 2.5 * u], gripper=1.0,
                     target_yaw=oy, step_clip=0.8 * u)
        robo.move_to(g, gripper=1.0, target_yaw=oy, step_clip=0.3 * u)
        robo.set_gripper(True, steps=5)
        robo.move_to([g[0], g[1], g[2] + 3.5 * u], gripper=-1.0)
        s = st()
        print("retry: holding=%s" % (s.holding,))
        if s.holding:
            grasp = g
            lift = [g[0], g[1], g[2] + 3.5 * u]

    # ---- phase 5: translate high toward goal ----
    high = lift[2]
    m = robo.move_to([desired[0], desired[1], high], gripper=-1.0,
                     step_clip=0.8 * u)
    print("translate: reached=%s steps=%d" % (m.reached, m.steps_used))

    # ---- phase 6: descend to goal ----
    m = robo.move_to(desired, gripper=-1.0, step_clip=0.4 * u)
    print("place: reached=%s dist=%.4f" % (m.reached, m.final_dist))

    # ---- phase 7: release ----
    robo.set_gripper(False, steps=4)
    s = st()
    print("done: holding=%s goal_dist=%.4f success=%s" % (s.holding, s.goal_dist, s.success))
