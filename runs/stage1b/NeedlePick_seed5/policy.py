import math
import numpy as np


def run(robo):
    s = robo.state()
    u = 0.01 * s.world_scale

    print("start: task=%s step=%d steps_left=%d tip=%s" %
          (robo.task, s.step, s.steps_left, s.tip_pos))

    # ---------------- Reach task (no movable object) ----------------
    if s.grasp_point is None:
        dg = s.desired_goal
        # hover above then descend
        robo.move_to([dg[0], dg[1], dg[2] + 2.5 * u], gripper=1.0,
                     step_clip=0.8 * u)
        robo.move_to([dg[0], dg[1], dg[2]], gripper=1.0,
                     step_clip=0.3 * u)
        print("reach done, goal_dist=%s" % (robo.state().goal_dist,))
        return

    g = s.grasp_point
    oyaw = s.object_yaw if s.object_yaw is not None else s.tip_euler[2]

    def do_grasp(g, oyaw):
        # hover + turn
        robo.move_to([g[0], g[1], g[2] + 2.5 * u], gripper=1.0,
                     target_yaw=oyaw, step_clip=0.8 * u)
        # slow descent
        robo.move_to([g[0], g[1], g[2]], gripper=1.0,
                     target_yaw=oyaw, step_clip=0.3 * u)
        grip = robo.set_gripper(True, steps=4)
        print("closed: jaw_final=%.3f blocked=%s" %
              (grip.jaw_opening_final, grip.jaws_blocked))

    # ---------------- Initial grasp ----------------
    do_grasp(g, oyaw)

    # lift and verify
    lift_z = g[2] + 3.5 * u
    robo.move_to([g[0], g[1], lift_z], gripper=-1.0)
    st = robo.state()
    print("after lift: holding=%s step=%d" % (st.holding, st.step))

    if not st.holding:
        # one retry if budget allows
        if st.steps_left < 18:
            print("grasp missed and low budget, aborting retry")
        else:
            print("grasp missed, retrying")
            robo.set_gripper(False, steps=3)
            do_grasp(g, oyaw)
            robo.move_to([g[0], g[1], lift_z], gripper=-1.0)
            st = robo.state()
            print("after retry lift: holding=%s step=%d" %
                  (st.holding, st.step))

    # ---------------- Transport ----------------
    dg = robo.state().desired_goal
    high = max(lift_z, dg[2] + 3.5 * u)
    robo.move_to([g[0], g[1], high], gripper=-1.0, step_clip=0.4 * u)
    robo.move_to([dg[0], dg[1], high], gripper=-1.0, step_clip=0.8 * u)
    robo.move_to([dg[0], dg[1], dg[2]], gripper=-1.0, step_clip=0.4 * u)
    robo.set_gripper(False, steps=4)

    st = robo.state()
    print("final: goal_dist=%.4f success=%s step=%d" %
          (st.goal_dist, st.success, st.step))
