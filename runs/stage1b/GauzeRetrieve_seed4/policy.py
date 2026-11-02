import math

def run(robo):
    s = robo.state()
    u = 0.01 * s.world_scale
    print("start:", s.tip_pos, "grasp:", s.grasp_point, "goal:", s.desired_goal,
          "steps_left:", s.steps_left)

    g = s.grasp_point
    if g is None:
        # pure reach task
        d = s.desired_goal
        robo.move_to([d[0], d[1], d[2] + 2.5 * u], gripper=1.0, step_clip=0.8 * u)
        robo.move_to([d[0], d[1], d[2]], gripper=1.0, step_clip=0.3 * u)
        return

    gx, gy, gz = g
    high = gz + 3.5 * u

    def attempt():
        st = robo.state()
        ob_yaw = st.object_yaw
        # hover + turn
        m = robo.move_to([gx, gy, gz + 2.5 * u], gripper=1.0,
                         target_yaw=ob_yaw, step_clip=0.8 * u)
        print("hover reached:", m.reached, "yaw_reached:", m.yaw_reached,
              "dist:", m.final_dist, "steps:", m.steps_used)
        # slow descent
        m = robo.move_to([gx, gy, gz], gripper=1.0,
                         target_yaw=ob_yaw, step_clip=0.3 * u)
        print("descend reached:", m.reached, "dist:", m.final_dist,
              "steps:", m.steps_used)
        # close
        gr = robo.set_gripper(True, steps=4)
        print("close jaws_final:", gr.jaw_opening_final,
              "blocked:", gr.jaws_blocked, "steps:", gr.steps_used)
        # lift
        m = robo.move_to([gx, gy, high], gripper=-1.0)
        st = robo.state()
        print("lift reached:", m.reached, "holding:", st.holding,
              "steps:", m.steps_used)
        return st.holding

    holding = attempt()

    if not holding:
        # one retry if budget allows
        st = robo.state()
        print("retry check steps_left:", st.steps_left)
        if st.steps_left > 20:
            robo.set_gripper(False, steps=3)
            st = robo.state()
            # re-read grasp point in case it moved
            g2 = st.grasp_point or (gx, gy, gz)
            gx, gy, gz = g2
            high = gz + 3.5 * u
            holding = attempt()
        if not holding:
            print("grasp failed, aborting")
            return

    # transport: high translate then descend
    st = robo.state()
    d = st.desired_goal
    dx, dy, dz = d
    m = robo.move_to([dx, dy, high], gripper=-1.0, step_clip=0.8 * u)
    print("translate reached:", m.reached, "dist:", m.final_dist,
          "steps:", m.steps_used)
    m = robo.move_to([dx, dy, dz], gripper=-1.0, step_clip=0.4 * u)
    print("descend-goal reached:", m.reached, "dist:", m.final_dist,
          "steps:", m.steps_used)
    robo.set_gripper(False, steps=4)
    st = robo.state()
    print("done goal_dist:", st.goal_dist, "success:", st.success)
