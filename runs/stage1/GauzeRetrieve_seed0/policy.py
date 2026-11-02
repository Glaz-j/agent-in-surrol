import math

def run(robo):
    s = robo.state()
    u = 0.01 * s.world_scale
    print("start:", s.tip_pos, "grasp:", s.grasp_point, "goal:", s.desired_goal,
          "steps_left:", s.steps_left)

    if s.grasp_point is None:
        # pure reach
        try:
            robo.move_to(list(s.desired_goal), gripper=1.0, step_clip=0.8*u)
        except BaseException:
            return
        return

    g = s.grasp_point
    oy = s.object_yaw if s.object_yaw is not None else s.tip_euler[2]
    high = g[2] + 3.5 * u

    def attempt():
        # hover over grasp point, aligned
        robo.move_to([g[0], g[1], g[2] + 2.5*u], gripper=1.0,
                     target_yaw=oy, step_clip=0.8*u)
        # slow descent to grasp point
        robo.move_to([g[0], g[1], g[2]], gripper=1.0, step_clip=0.3*u)
        # close jaws
        gr = robo.set_gripper(True, steps=5)
        print("close jaw_final=%.3f blocked=%s" % (gr.jaw_opening_final, gr.jaws_blocked))
        # lift holding closed
        robo.move_to([g[0], g[1], high], gripper=-1.0, step_clip=0.4*u)
        return robo.state().holding

    try:
        holding = attempt()
        print("holding after lift:", holding)

        if not holding and robo.state().steps_left > 12:
            print("retry grasp")
            robo.move_to([g[0], g[1], g[2] + 2.5*u], gripper=1.0, step_clip=0.8*u)
            robo.move_to([g[0], g[1], g[2]], gripper=1.0, step_clip=0.3*u)
            gr = robo.set_gripper(True, steps=5)
            print("close2 jaw_final=%.3f blocked=%s" % (gr.jaw_opening_final, gr.jaws_blocked))
            robo.move_to([g[0], g[1], high], gripper=-1.0, step_clip=0.4*u)
            holding = robo.state().holding
            print("holding after lift2:", holding)

        st = robo.state()
        dx, dy, dz = st.desired_goal
        # translate high
        robo.move_to([dx, dy, high], gripper=-1.0, step_clip=0.8*u)
        # descend to goal
        robo.move_to([dx, dy, dz], gripper=-1.0, step_clip=0.4*u)
        # release
        robo.set_gripper(False, steps=4)
        print("done. goal_dist:", robo.state().goal_dist, "success:", robo.done)
    except BaseException as e:
        print("episode end:", type(e).__name__)
        return
