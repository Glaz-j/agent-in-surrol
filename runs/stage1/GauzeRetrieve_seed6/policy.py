import math
import numpy as np


def run(robo):
    u = 0.01 * robo.world_scale

    st = robo.state()
    print("start step=%d steps_left=%d tip=%s" % (st.step, st.steps_left, st.tip_pos))
    print("grasp_point=%s object_yaw=%s desired_goal=%s goal_dist=%.4f"
          % (st.grasp_point, st.object_yaw, st.desired_goal, st.goal_dist))

    if st.grasp_point is None:
        # pure reach task
        dg = st.desired_goal
        robo.move_to([dg[0], dg[1], dg[2] + 2.5 * u], 1.0, step_clip=0.8 * u)
        robo.move_to([dg[0], dg[1], dg[2]], 1.0)
        return

    g = list(st.grasp_point)
    yaw = st.object_yaw
    if yaw is None:
        yaw = st.tip_euler[2]

    def lift_and_check(high):
        robo.move_to([g[0], g[1], high], -1.0, step_clip=0.4 * u, max_steps=10)
        s = robo.state()
        return s.holding

    def do_grasp():
        # hover above grasp point
        robo.move_to([g[0], g[1], g[2] + 2.5 * u], 1.0,
                     target_yaw=yaw, step_clip=0.8 * u, max_steps=15)
        # slow descent onto grasp point
        robo.move_to([g[0], g[1], g[2]], 1.0,
                     target_yaw=yaw, step_clip=0.3 * u, max_steps=12)
        gr = robo.set_gripper(True, steps=4)
        print("close: jaw=%.3f blocked=%s constraint=%s"
              % (gr.jaw_opening_final, gr.jaws_blocked, gr.grasp_constraint))
        if gr.jaw_opening_final < 0.05 and not gr.jaws_blocked:
            return False
        return True

    high = g[2] + 3.5 * u

    ok = do_grasp()
    if not ok:
        # one retry: reopen, descend, close again
        print("first close on air, retry")
        robo.set_gripper(False, steps=3)
        do_grasp()

    holding = lift_and_check(high)
    s = robo.state()
    print("after lift holding=%s step=%d" % (holding, s.step))

    if not holding:
        # try to recover once with small vertical wiggle then re-grip
        s = robo.state()
        print("grasp missed, holding False, attempt re-grip")
        robo.move_to([g[0], g[1], g[2] + 2.5 * u], 1.0,
                     target_yaw=yaw, step_clip=0.8 * u, max_steps=10)
        robo.move_to([g[0], g[1], g[2]], 1.0,
                     target_yaw=yaw, step_clip=0.3 * u, max_steps=10)
        robo.set_gripper(True, steps=4)
        holding = lift_and_check(high)
        print("second lift holding=%s" % holding)

    if not holding:
        print("giving up grasp")
        return

    # transport: translate high, then descend to goal
    dg = list(robo.state().desired_goal)
    robo.move_to([dg[0], dg[1], high], -1.0, step_clip=0.8 * u, max_steps=15)
    robo.move_to([dg[0], dg[1], dg[2]], -1.0, step_clip=0.4 * u, max_steps=12)
    s = robo.state()
    print("at goal goal_dist=%.4f holding=%s" % (s.goal_dist, s.holding))
    if not s.terminated:
        robo.set_gripper(False, steps=4)
    print("done")
