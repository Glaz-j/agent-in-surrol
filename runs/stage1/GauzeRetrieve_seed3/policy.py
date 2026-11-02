import math

def run(robo):
    u = 0.01 * robo.world_scale  # 0.05

    st = robo.state()
    print("start step", st.step, "steps_left", st.steps_left,
          "tip", st.tip_pos, "grasp", st.grasp_point, "goal", st.desired_goal,
          "holding", st.holding)

    g = st.grasp_point
    if g is None:
        # pure reach task
        d = st.desired_goal
        robo.move_to([d[0], d[1], d[2] + 2.5 * u], gripper=1.0, step_clip=0.8 * u)
        robo.move_to([d[0], d[1], d[2]], gripper=1.0, step_clip=0.3 * u)
        return

    yaw = st.object_yaw if st.object_yaw is not None else 0.0
    d = st.desired_goal

    def attempt():
        # hover
        try:
            robo.move_to([g[0], g[1], g[2] + 2.5 * u], gripper=1.0,
                         target_yaw=yaw, step_clip=0.8 * u, max_steps=8)
        except Exception as e:
            print("hover err", e)
        if robo.done:
            return True
        # slow descent
        try:
            robo.move_to([g[0], g[1], g[2]], gripper=1.0,
                         step_clip=0.3 * u, max_steps=8)
        except Exception as e:
            print("descend err", e)
        if robo.done:
            return True
        try:
            grip = robo.set_gripper(True, steps=4)
            print("grip jaw_final", grip.jaw_opening_final,
                  "blocked", grip.jaws_blocked)
        except Exception as e:
            print("grip err", e)
            return False
        if robo.done:
            return True
        # lift
        try:
            robo.move_to([g[0], g[1], g[2] + 3.5 * u], gripper=-1.0,
                         step_clip=0.4 * u, max_steps=6)
        except Exception as e:
            print("lift err", e)
        if robo.done:
            return True
        s = robo.state()
        print("after lift holding", s.holding, "step", s.step)
        return s.holding

    print("--- attempt 1 ---")
    held = attempt()
    if robo.done:
        return

    if not held:
        s = robo.state()
        if s.steps_left > 15:
            print("--- attempt 2 ---")
            try:
                robo.set_gripper(False, steps=3)
            except Exception as e:
                print("open err", e)
            if robo.done:
                return
            held = attempt()
            if robo.done:
                return
        if not held:
            print("grasp failed, giving up")
            return

    # high translate
    high = g[2] + 3.5 * u
    print("--- transport ---")
    try:
        robo.move_to([d[0], d[1], high], gripper=-1.0,
                     step_clip=0.8 * u, max_steps=20)
    except Exception as e:
        print("translate err", e)
    if robo.done:
        return
    try:
        robo.move_to([d[0], d[1], d[2]], gripper=-1.0,
                     step_clip=0.4 * u, max_steps=12)
    except Exception as e:
        print("descend goal err", e)
    if robo.done:
        return
    try:
        robo.set_gripper(False, steps=4)
    except Exception as e:
        print("release err", e)
    print("done, final state:", robo.state().success, robo.state().goal_dist)
