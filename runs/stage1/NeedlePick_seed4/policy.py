import math
import numpy as np


def run(robo):
    s = robo.state()
    u = 0.01 * s.world_scale
    print("start step=%d steps_left=%d tip=%s" % (s.step, s.steps_left, s.tip_pos))

    g = s.grasp_point
    dg = s.desired_goal
    if g is None:
        # pure reach task
        robo.move_to([dg[0], dg[1], dg[2] + 2.5 * u], gripper=1.0, step_clip=0.8 * u)
        robo.move_to(list(dg), gripper=1.0, step_clip=0.3 * u)
        return

    oy = s.object_yaw if s.object_yaw is not None else s.tip_euler[2]
    print("grasp=%s goal=%s yaw=%.3f" % (g, dg, oy))

    def attempt():
        st = robo.state()
        gg = st.grasp_point
        yy = st.object_yaw if st.object_yaw is not None else st.tip_euler[2]
        # hover above grasp point
        robo.move_to([gg[0], gg[1], gg[2] + 2.5 * u], gripper=1.0,
                     target_yaw=yy, step_clip=0.8 * u)
        # slow descent
        robo.move_to([gg[0], gg[1], gg[2]], gripper=1.0, step_clip=0.3 * u,
                     target_yaw=yy, yaw_step_clip=math.pi / 6)
        grip = robo.set_gripper(True, steps=4)
        print("closed jaw_final=%.3f blocked=%s" % (grip.jaw_opening_final, grip.jaws_blocked))
        # lift
        robo.move_to([gg[0], gg[1], gg[2] + 3.5 * u], gripper=-1.0)
        return robo.state().holding

    held = attempt()
    print("holding after lift = %s" % held)

    if not held:
        # one retry
        robo.set_gripper(False, steps=4)
        held = attempt()
        print("holding after retry = %s" % held)

    if not held:
        print("grasp failed, giving up")
        return

    st = robo.state()
    gg = st.grasp_point
    dg = st.desired_goal
    high = gg[2] + 3.5 * u
    # lift straight (already lifted in attempt, but re-issue to be safe)
    robo.move_to([gg[0], gg[1], high], gripper=-1.0)
    # translate high
    robo.move_to([dg[0], dg[1], high], gripper=-1.0, step_clip=0.8 * u)
    # descend
    robo.move_to([dg[0], dg[1], dg[2]], gripper=-1.0, step_clip=0.4 * u)
    # release
    robo.set_gripper(False, steps=4)
    print("done, goal_dist=%.4f" % robo.state().goal_dist)
