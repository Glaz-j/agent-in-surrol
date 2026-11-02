import math
import numpy as np


def run(robo):
    st = robo.state()
    u = 0.01 * st.world_scale
    print("start: step=%d left=%d tip=%s" % (st.step, st.steps_left, st.tip_pos))

    g = st.grasp_point
    dg = st.desired_goal

    if g is None:
        # pure reach
        robo.move_to([dg[0], dg[1], dg[2] + 2.5 * u], gripper=1.0, step_clip=0.8 * u)
        robo.move_to([dg[0], dg[1], dg[2]], gripper=1.0, step_clip=0.4 * u)
        return

    gx, gy, gz = g
    dx, dy, dz = dg
    yaw = st.object_yaw

    # Hover over the gauze
    print("hover")
    robo.move_to([gx, gy, gz + 2.5 * u], gripper=1.0,
                 target_yaw=yaw, step_clip=0.8 * u)
    # Slow descent
    print("descend")
    robo.move_to([gx, gy, gz], gripper=1.0, target_yaw=yaw, step_clip=0.3 * u)
    # Close
    print("close")
    grip = robo.set_gripper(True, steps=4)
    print("jaw_final=%.3f blocked=%s" % (grip.jaw_opening_final, grip.jaws_blocked))

    # Lift
    print("lift")
    robo.move_to([gx, gy, gz + 3.5 * u], gripper=-1.0, step_clip=0.4 * u)
    s2 = robo.state()
    print("after lift holding=%s" % (s2.holding,))

    if not s2.holding and not s2.terminated:
        # one retry
        print("retry")
        robo.move_to([gx, gy, gz + 2.5 * u], gripper=1.0,
                     target_yaw=yaw, step_clip=0.8 * u)
        robo.move_to([gx, gy, gz], gripper=1.0, target_yaw=yaw, step_clip=0.3 * u)
        robo.set_gripper(True, steps=4)
        robo.move_to([gx, gy, gz + 3.5 * u], gripper=-1.0, step_clip=0.4 * u)
        s2 = robo.state()
        print("after retry holding=%s" % (s2.holding,))
        if not s2.holding:
            print("grasp failed; giving up")
            return

    high = gz + 3.5 * u
    # Re-read goal in case it shifted
    dg = robo.state().desired_goal
    dx, dy, dz = dg

    # Translate high
    print("translate high")
    robo.move_to([dx, dy, high], gripper=-1.0, step_clip=0.8 * u)
    # Descend
    print("descend to goal")
    robo.move_to([dx, dy, dz], gripper=-1.0, step_clip=0.4 * u)
    # Release
    print("release")
    robo.set_gripper(False, steps=4)
    print("done")
