import math

def run(robo):
    s = robo.state()
    u = 0.01 * s.world_scale

    # If there's no grasp point, it's a pure reach task.
    if s.grasp_point is None:
        print("reach task, moving to desired goal")
        robo.move_to(list(s.desired_goal), gripper=1.0, step_clip=0.8 * u)
        return

    g = list(s.grasp_point)
    dg = list(s.desired_goal)
    yaw = s.object_yaw if s.object_yaw is not None else s.tip_euler[2]
    high = g[2] + 3.5 * u

    print("start tip", s.tip_pos, "grasp", g, "goal", dg, "steps_left", s.steps_left)

    def grasp_attempt():
        # hover above grasp point
        robo.move_to([g[0], g[1], g[2] + 2.5 * u], gripper=1.0,
                     target_yaw=yaw, step_clip=0.8 * u)
        # slow descent to the exact grasp point
        m = robo.move_to([g[0], g[1], g[2]], gripper=1.0,
                         target_yaw=yaw, step_clip=0.3 * u)
        print("descend reached", m.reached, "dist", m.final_dist)
        gripper = robo.set_gripper(True, steps=4)
        print("close: jaw_final", gripper.jaw_opening_final,
              "blocked", gripper.jaws_blocked)
        # lift, gripper held closed
        robo.move_to([g[0], g[1], high], gripper=-1.0)
        st = robo.state()
        print("after lift holding", st.holding, "object_pos", st.object_pos)
        return st

    try:
        st = grasp_attempt()
        if not st.holding:
            print("grasp missed, retry")
            robo.set_gripper(False, steps=3)
            st = grasp_attempt()
            if not st.holding:
                print("second grasp missed, giving up")
                return

        # Transport: translate high, then descend.
        print("transporting")
        robo.move_to([dg[0], dg[1], high], gripper=-1.0, step_clip=0.8 * u)
        robo.move_to([dg[0], dg[1], dg[2]], gripper=-1.0, step_clip=0.4 * u)
        robo.set_gripper(False, steps=4)
        print("released, goal_dist", robo.state().goal_dist)
    except Exception as e:
        print("exception:", repr(e))
