import math


def run(robo):
    s = robo.state()
    u = 0.01 * s.world_scale
    print("start", s.task, "step", s.step, "left", s.steps_left,
          "tip", s.tip_pos, "grasp", s.grasp_point, "goal", s.desired_goal)

    if s.grasp_point is None:
        # pure reach
        g = s.desired_goal
        robo.move_to([g[0], g[1], g[2] + 2.5 * u], gripper=1.0, step_clip=0.8 * u)
        robo.move_to([g[0], g[1], g[2]], gripper=1.0, step_clip=0.3 * u)
        return

    def grasp(g, yaw, clip_hover=0.8, clip_desc=0.3):
        robo.move_to([g[0], g[1], g[2] + 2.5 * u], gripper=1.0,
                     target_yaw=yaw, step_clip=clip_hover * u)
        robo.move_to([g[0], g[1], g[2]], gripper=1.0,
                     target_yaw=yaw, step_clip=clip_desc * u)
        gr = robo.set_gripper(True, steps=4)
        print("  closed jaw", gr.jaw_opening_final, "blocked", gr.jaws_blocked)
        robo.move_to([g[0], g[1], g[2] + 3.5 * u], gripper=-1.0)
        return robo.state().holding

    g = s.grasp_point
    yaw = s.object_yaw
    held = grasp(g, yaw)
    print("after grasp holding", held, "left", robo.state().steps_left)

    if not held:
        s2 = robo.state()
        if s2.steps_left > 18:
            print("retry grasp")
            s2 = robo.state()
            g2 = s2.grasp_point
            if g2 is not None:
                held = grasp(g2, s2.object_yaw)
                print("retry holding", held, "left", robo.state().steps_left)

    s = robo.state()
    high = g[2] + 3.5 * u
    dg = s.desired_goal
    if s.holding:
        g = s.grasp_point if s.grasp_point is not None else g
        high = g[2] + 3.5 * u

    print("lift placement, holding", robo.state().holding, "left", robo.state().steps_left)
    robo.move_to([g[0], g[1], high], gripper=-1.0)
    robo.move_to([dg[0], dg[1], high], gripper=-1.0, step_clip=0.8 * u)
    robo.move_to([dg[0], dg[1], dg[2]], gripper=-1.0, step_clip=0.4 * u)
    robo.set_gripper(False, steps=4)
    print("done left", robo.state().steps_left, "dist", robo.state().goal_dist)
