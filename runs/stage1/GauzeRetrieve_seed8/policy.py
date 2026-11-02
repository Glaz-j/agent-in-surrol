import math
import numpy as np


def run(robo):
    try:
        _run(robo)
    except EpisodeFinished:
        return


def _run(robo):
    s = robo.state()
    u = 0.01 * s.world_scale
    print("start: step=%d left=%d tip=%s grasp=%s goal=%s" % (
        s.step, s.steps_left, s.tip_pos, s.grasp_point, s.desired_goal))

    g = s.grasp_point
    dg = s.desired_goal

    if g is None:
        # pure reach task
        robo.move_to([dg[0], dg[1], dg[2] + 2.0 * u], gripper=1.0, step_clip=0.8 * u)
        robo.move_to([dg[0], dg[1], dg[2]], gripper=1.0, step_clip=0.4 * u)
        return

    yaw = s.object_yaw

    def gap():
        return 3.5 * u

    # ---- Phase 1: hover above grasp point ----
    print("phase1: hover")
    h = robo.move_to([g[0], g[1], g[2] + 2.5 * u], gripper=1.0,
                     target_yaw=yaw, step_clip=0.8 * u)
    print("  hover reached=%s steps=%d" % (h.reached, h.steps_used))
    if h.terminated:
        return

    # ---- Phase 2: slow descent onto grasp point ----
    print("phase2: descend")
    d = robo.move_to([g[0], g[1], g[2]], gripper=1.0,
                     target_yaw=yaw, step_clip=0.3 * u, max_steps=20)
    print("  descend reached=%s dist=%.4f steps=%d" % (d.reached, d.final_dist, d.steps_used))
    if d.terminated:
        return

    # ---- Phase 3: close jaws ----
    print("phase3: close")
    gr = robo.set_gripper(True, steps=4)
    print("  close jaw=%.3f blocked=%s grasp=%s" % (
        gr.jaw_opening_final, gr.jaws_blocked, gr.grasp_constraint))
    if gr.terminated:
        return

    # ---- Phase 4: lift ----
    print("phase4: lift")
    high = g[2] + gap()
    lf = robo.move_to([g[0], g[1], high], gripper=-1.0,
                      target_yaw=yaw, step_clip=0.4 * u, max_steps=15)
    print("  lift reached=%s steps=%d" % (lf.reached, lf.steps_used))
    if lf.terminated:
        return

    st = robo.state()
    print("  holding=%s" % st.holding)

    if not st.holding:
        # one retry
        attempt = _retry(robo, u, yaw)
        if not attempt:
            return

    # ---- Phase 5: translate high to above goal ----
    print("phase5: transport")
    hg = dg[2] + gap()
    tr = robo.move_to([dg[0], dg[1], hg], gripper=-1.0,
                      target_yaw=yaw, step_clip=0.8 * u, max_steps=20)
    print("  transport reached=%s steps=%d" % (tr.reached, tr.steps_used))
    if tr.terminated:
        return

    # ---- Phase 6: descend to goal ----
    print("phase6: descend-goal")
    dd = robo.move_to([dg[0], dg[1], dg[2]], gripper=-1.0,
                      target_yaw=yaw, step_clip=0.4 * u, max_steps=15)
    print("  descend2 reached=%s dist=%.4f steps=%d" % (dd.reached, dd.final_dist, dd.steps_used))
    if dd.terminated:
        return

    # ---- Phase 7: release ----
    print("phase7: release")
    robo.set_gripper(False, steps=4)
    print("done")


def _retry(robo, u, yaw):
    s = robo.state()
    g = s.grasp_point
    if g is None:
        return False
    print("retry: reopen & descend")
    robo.set_gripper(False, steps=3)
    if robo.state().terminated:
        return False
    robo.move_to([g[0], g[1], g[2] + 2.0 * u], gripper=1.0,
                 target_yaw=yaw, step_clip=0.8 * u, max_steps=8)
    if robo.state().terminated:
        return False
    robo.move_to([g[0], g[1], g[2]], gripper=1.0,
                 target_yaw=yaw, step_clip=0.3 * u, max_steps=10)
    if robo.state().terminated:
        return False
    robo.set_gripper(True, steps=4)
    if robo.state().terminated:
        return False
    high = g[2] + 3.5 * u
    robo.move_to([g[0], g[1], high], gripper=-1.0,
                 target_yaw=yaw, step_clip=0.4 * u, max_steps=12)
    if robo.state().terminated:
        return False
    st = robo.state()
    print("retry holding=%s" % st.holding)
    return st.holding
