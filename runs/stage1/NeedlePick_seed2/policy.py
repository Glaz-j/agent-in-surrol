import math

def run(robo):
    u = 0.01 * robo.state().world_scale
    st = robo.state()
    print("initial state:", st.tip_pos, "grasp", st.grasp_point, "goal", st.desired_goal, "steps_left", st.steps_left)

    g = st.grasp_point
    dg = st.desired_goal

    if g is None:
        # pure reach task
        robo.move_to(list(dg), gripper=1.0, step_clip=0.8 * u, tol=0.005)
        return

    oy = st.object_yaw

    # Phase 1: hover above grasp point
    hover = [g[0], g[1], g[2] + 2.5 * u]
    m = robo.move_to(hover, gripper=1.0, target_yaw=oy, step_clip=0.8 * u, max_steps=20)
    print("hover", m.reached, m.final_dist, "steps_left", robo.state().steps_left)
    if m.terminated:
        return

    # Phase 2: slow descent to grasp point
    m = robo.move_to(list(g), gripper=1.0, target_yaw=oy, step_clip=0.3 * u, max_steps=10)
    print("descend", m.reached, m.final_dist, "steps_left", robo.state().steps_left)
    if m.terminated:
        return

    # Phase 3: close jaws
    grip = robo.set_gripper(True, steps=4)
    print("close", grip.jaw_opening_final, "blocked", grip.jaws_blocked, "steps_left", robo.state().steps_left)
    if grip.terminated:
        return

    # Phase 4: lift
    high = g[2] + 3.5 * u
    m = robo.move_to([g[0], g[1], high], gripper=-1.0, max_steps=10)
    print("lift", m.reached, "holding", robo.state().holding, "steps_left", robo.state().steps_left)
    if m.terminated:
        return

    holding = robo.state().holding

    if not holding:
        # one retry
        print("grasp missed, retrying")
        robo.set_gripper(False, steps=4)
        m = robo.move_to(list(g), gripper=1.0, target_yaw=oy, step_clip=0.3 * u, max_steps=10)
        if m.terminated:
            return
        grip = robo.set_gripper(True, steps=4)
        if grip.terminated:
            return
        m = robo.move_to([g[0], g[1], high], gripper=-1.0, max_steps=10)
        if m.terminated:
            return
        print("retry holding", robo.state().holding, "steps_left", robo.state().steps_left)

    # Phase 5: translate high to above goal
    m = robo.move_to([dg[0], dg[1], high], gripper=-1.0, step_clip=0.8 * u, max_steps=20)
    print("translate", m.reached, "steps_left", robo.state().steps_left)
    if m.terminated:
        return

    # Phase 6: descend to goal
    m = robo.move_to([dg[0], dg[1], dg[2]], gripper=-1.0, step_clip=0.4 * u, max_steps=15)
    print("descend goal", m.reached, m.final_dist, "steps_left", robo.state().steps_left)
    if m.terminated:
        return

    # Phase 7: release
    robo.set_gripper(False, steps=4)
    print("done, steps_left", robo.state().steps_left)
