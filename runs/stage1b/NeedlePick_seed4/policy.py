import math
import time


def run(robo):
    try:
        s = robo.state()
        u = 0.01 * s.world_scale

        def log(msg):
            print("[NeedlePick] " + msg)

        log("start tip=%s grasp=%s goal=%s steps_left=%d" % (
            s.tip_pos, s.grasp_point, s.desired_goal, s.steps_left))

        # If already done, nothing to do.
        if s.terminated or s.truncated:
            return

        g = s.grasp_point
        if g is None:
            # pure reach to desired_goal
            robo.move_to(list(s.desired_goal), gripper=1.0, step_clip=0.8 * u)
            return

        g = list(g)
        yaw = s.object_yaw

        # ---- 1. hover above grasp point and align yaw ----
        hover = [g[0], g[1], g[2] + 2.5 * u]
        robo.move_to(hover, gripper=1.0, target_yaw=yaw, step_clip=0.8 * u,
                     max_steps=15)
        log("hover done, tip=%s" % (robo.state().tip_pos,))

        st = robo.state()
        if st.terminated or st.truncated:
            return

        # ---- 2. slow descent to grasp point ----
        robo.move_to([g[0], g[1], g[2]], gripper=1.0, target_yaw=yaw,
                     step_clip=0.3 * u, max_steps=12)
        log("descend done, tip=%s jaw=%s" % (
            robo.state().tip_pos, robo.state().jaw_opening))

        st = robo.state()
        if st.terminated or st.truncated:
            return

        # ---- 3. close jaws ----
        gr = robo.set_gripper(True, steps=4)
        log("closed jaw_final=%.3f blocked=%s" % (
            gr.jaw_opening_final, gr.jaws_blocked))

        if gr.terminated or gr.truncated:
            return

        # ---- 4. lift and verify ----
        lift = [g[0], g[1], g[2] + 3.5 * u]
        robo.move_to(lift, gripper=-1.0, max_steps=10)
        st = robo.state()
        log("lift done holding=%s" % st.holding)

        if st.terminated or st.truncated:
            return

        if not st.holding:
            # one retry
            log("grasp missed, retrying")
            robo.set_gripper(False, steps=3)
            st = robo.state()
            if st.terminated or st.truncated:
                return
            if st.steps_left < 18:
                # not enough budget for full retry; just try carrying
                log("low budget, attempt carry anyway")
            else:
                robo.move_to(hover, gripper=1.0, target_yaw=s.object_yaw,
                             step_clip=0.8 * u, max_steps=10)
                robo.move_to([g[0], g[1], g[2]], gripper=1.0,
                             target_yaw=s.object_yaw, step_clip=0.3 * u,
                             max_steps=8)
                robo.set_gripper(True, steps=4)
                robo.move_to(lift, gripper=-1.0, max_steps=10)
                st = robo.state()
                log("retry holding=%s" % st.holding)
                if st.terminated or st.truncated:
                    return

        # ---- 5. transport high, then descend ----
        desired = list(robo.state().desired_goal)
        high = g[2] + 3.5 * u
        robo.move_to([desired[0], desired[1], high], gripper=-1.0,
                     step_clip=0.8 * u, max_steps=20)
        st = robo.state()
        log("translate done tip=%s goal_dist=%.3f" % (
            st.tip_pos, st.goal_dist))
        if st.terminated or st.truncated:
            return

        robo.move_to([desired[0], desired[1], desired[2]], gripper=-1.0,
                     step_clip=0.4 * u, max_steps=12)
        st = robo.state()
        log("final descend done tip=%s goal_dist=%.3f" % (
            st.tip_pos, st.goal_dist))
        if st.terminated or st.truncated:
            return

        # ---- 6. release ----
        robo.set_gripper(False, steps=4)
        log("released, done")

    except BaseException as e:
        # EpisodeFinished or any other termination
        print("[NeedlePick] end: %r" % (e,))
        raise
