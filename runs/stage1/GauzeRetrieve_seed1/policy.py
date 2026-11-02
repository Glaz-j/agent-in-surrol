import math
import numpy as np


def run(robo):
    st = robo.state()
    u = 0.01 * st.world_scale

    print("start: step=%d steps_left=%d tip=%s" % (st.step, st.steps_left, st.tip_pos))
    print("grasp=%s desired=%s goal_dist=%.4f yaw=%s" % (
        st.grasp_point, st.desired_goal, st.goal_dist, st.object_yaw))

    def safe_move(*args, **kwargs):
        try:
            return robo.move_to(*args, **kwargs)
        except BaseException as e:
            # EpisodeFinished must propagate, only swallow ToolError-ish
            if type(e).__name__ == "EpisodeFinished":
                raise
            print("move_to failed:", repr(e))
            return None

    def safe_grip(*args, **kwargs):
        try:
            return robo.set_gripper(*args, **kwargs)
        except BaseException as e:
            if type(e).__name__ == "EpisodeFinished":
                raise
            print("set_gripper failed:", repr(e))
            return None

    def check_done():
        s = robo.state()
        if s.terminated or s.truncated:
            return True
        return False

    g = st.grasp_point

    # Pure reach task fallback
    if g is None:
        d = st.desired_goal
        print("reach task, moving to goal directly")
        safe_move([d[0], d[1], d[2]], gripper=1.0, step_clip=0.8 * u)
        return

    d = st.desired_goal
    obj_yaw = st.object_yaw if st.object_yaw is not None else st.tip_euler[2]

    # Phase 1: hover above the grasp point, aligned with object yaw
    hover_z = g[2] + 2.5 * u
    print("phase 1: hover at z=%.4f" % hover_z)
    safe_move([g[0], g[1], hover_z], gripper=1.0,
              target_yaw=obj_yaw, step_clip=0.8 * u)
    if check_done():
        return

    # Phase 2: slow descent to grasp point
    print("phase 2: descend to grasp point")
    safe_move([g[0], g[1], g[2]], gripper=1.0, step_clip=0.3 * u)
    if check_done():
        return

    # Phase 3: close jaws
    print("phase 3: close jaws")
    grip = safe_grip(True, steps=4)
    if grip is not None:
        print("  jaw_open=%.3f blocked=%s" % (grip.jaw_opening_final, grip.jaws_blocked))
    if check_done():
        return

    # Phase 4: lift straight up holding the object
    lift_z = g[2] + 3.5 * u
    print("phase 4: lift to z=%.4f" % lift_z)
    safe_move([g[0], g[1], lift_z], gripper=-1.0)
    if check_done():
        return

    s = robo.state()
    holding = s.holding
    print("  holding after lift: %s" % holding)

    # Retry once if the grasp missed and we have enough steps left
    if not holding and s.steps_left > 12:
        print("retry: reopen and re-grasp")
        safe_grip(False, steps=3)
        safe_move([g[0], g[1], g[2] + 2.5 * u], gripper=1.0,
                  target_yaw=obj_yaw, step_clip=0.8 * u)
        if check_done():
            return
        safe_move([g[0], g[1], g[2]], gripper=1.0, step_clip=0.3 * u)
        if check_done():
            return
        safe_grip(True, steps=4)
        if check_done():
            return
        safe_move([g[0], g[1], lift_z], gripper=-1.0)
        if check_done():
            return
        s = robo.state()
        holding = s.holding
        print("  holding after retry: %s" % holding)

    if not holding:
        print("grasp failed, returning")
        return

    # Phase 5: translate high to above goal
    print("phase 5: translate high to x=%.3f y=%.3f" % (d[0], d[1]))
    safe_move([d[0], d[1], lift_z], gripper=-1.0, step_clip=0.8 * u)
    if check_done():
        return

    # Phase 6: descend to goal
    print("phase 6: descend to goal z=%.4f" % d[2])
    safe_move([d[0], d[1], d[2]], gripper=-1.0, step_clip=0.4 * u)
    if check_done():
        return

    # Phase 7: release
    print("phase 7: release")
    safe_grip(False, steps=4)

    s = robo.state()
    print("final: goal_dist=%.4f success=%s holding=%s" % (s.goal_dist, s.success, s.holding))
