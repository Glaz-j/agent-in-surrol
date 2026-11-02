def run(robo):
    import math

    try:
        s = robo.state()
        u = 0.01 * s.world_scale

        print("task:", robo.task)
        print("step:", s.step, "steps_left:", s.steps_left)
        print("tip:", s.tip_pos)
        print("grasp_point:", s.grasp_point)
        print("desired_goal:", s.desired_goal)
        print("object_yaw:", s.object_yaw)

        g = s.grasp_point
        d = s.desired_goal

        # Pure reach task (no movable object)
        if g is None:
            robo.move_to([d[0], d[1], d[2] + 2.5 * u], gripper=1.0, step_clip=0.8 * u)
            robo.move_to([d[0], d[1], d[2]], gripper=1.0, step_clip=0.4 * u)
            return

        def attempt(offset_xy=(0.0, 0.0), do_retry=True):
            s2 = robo.state()
            gx = g[0] + offset_xy[0]
            gy = g[1] + offset_xy[1]
            gz = g[2]
            oy = s2.object_yaw

            # Hover above grasp point + align yaw
            robo.move_to([gx, gy, gz + 2.5 * u], gripper=1.0,
                         target_yaw=oy, step_clip=0.8 * u)
            # Slow descent to grasp point
            robo.move_to([gx, gy, gz], gripper=1.0,
                         target_yaw=oy, step_clip=0.3 * u)
            # Close
            robo.set_gripper(True, steps=4)
            # Lift straight up
            robo.move_to([gx, gy, gz + 3.5 * u], gripper=-1.0)
            return robo.state()

        st = attempt()
        if not st.holding and st.steps_left > 15:
            print("grasp missed, retrying")
            robo.set_gripper(False, steps=3)
            st = attempt()

        if not st.holding:
            print("still not holding; proceeding anyway")

        # Transport
        s3 = robo.state()
        high = s3.tip_pos[2]
        d = s3.desired_goal
        robo.move_to([d[0], d[1], high], gripper=-1.0, step_clip=0.8 * u)
        robo.move_to([d[0], d[1], d[2]], gripper=-1.0, step_clip=0.4 * u)
        robo.set_gripper(False, steps=4)
        print("done, goal_dist:", robo.state().goal_dist)

    except Exception as e:
        print("error:", e)
