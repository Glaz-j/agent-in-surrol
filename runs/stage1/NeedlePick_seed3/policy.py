import math
import numpy as np


def run(robo):
    st = robo.state()
    u = 0.01 * st.world_scale
    print("task:", robo.task)
    print("step0 tip:", st.tip_pos, "grasp:", st.grasp_point,
          "desired:", st.desired_goal, "yaw:", st.object_yaw,
          "steps_left:", st.steps_left)

    g = st.grasp_point
    if g is None:
        # pure reach task
        d = st.desired_goal
        robo.move_to([d[0], d[1], d[2] + 2.5 * u], gripper=1.0,
                     step_clip=0.8 * u)
        robo.move_to([d[0], d[1], d[2]], gripper=1.0, step_clip=0.3 * u)
        return

    yaw = st.object_yaw if st.object_yaw is not None else st.tip_euler[2]

    def grasp_cycle():
        # hover
        robo.move_to([g[0], g[1], g[2] + 2.5 * u], gripper=1.0,
                     target_yaw=yaw, step_clip=0.8 * u, max_steps=20)
        # slow descent
        robo.move_to([g[0], g[1], g[2]], gripper=1.0,
                     target_yaw=yaw, step_clip=0.3 * u, max_steps=20)
        # close
        robo.set_gripper(True, steps=4)
        # lift
        robo.move_to([g[0], g[1], g[2] + 3.5 * u], gripper=-1.0,
                     target_yaw=yaw, max_steps=20)
        return robo.state().holding

    ok = grasp_cycle()
    print("after grasp holding:", ok, "step:", robo.state().step)

    if not ok:
        print("grasp missed, retry")
        try:
            robo.set_gripper(False, steps=3)
        except Exception:
            pass
        ok = grasp_cycle()
        print("after retry holding:", ok, "step:", robo.state().step)

    if not ok:
        print("grasp failed; aborting")
        return

    st = robo.state()
    d = st.desired_goal
    high = g[2] + 3.5 * u
    # translate high
    robo.move_to([d[0], d[1], high], gripper=-1.0,
                 target_yaw=yaw, step_clip=0.8 * u, max_steps=25)
    # descend
    robo.move_to([d[0], d[1], d[2]], gripper=-1.0,
                 target_yaw=yaw, step_clip=0.4 * u, max_steps=20)
    print("at goal, holding:", robo.state().holding,
          "goal_dist:", robo.state().goal_dist)
    robo.set_gripper(False, steps=4)
    print("done, success:", robo.state().success)
