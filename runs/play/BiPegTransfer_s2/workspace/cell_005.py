print("step", robo.state(0).step, "left", robo.state(0).steps_left, "obj", robo.state(0).object_pos)
if not robo.done:
    gp = [2.658, -0.005, 3.608]
    m = robo.move_to(gp, 1.0, arm=0, step_clip=0.05, max_steps=3, tol=0.005)
    rep("re-grab descend", m, 0)
    g = robo.set_gripper(True, arm=0, steps=2)
    print("re-grab close: jaw ->", round(g.jaw_opening_final,3), "blocked", g.jaws_blocked,
          "step", robo.state(0).step, "left", robo.state(0).steps_left)
    if g.jaw_opening_final > 0.05:
        tgt = np.array(robo.state(0).desired_goal) + np.array([0.004, 0.024, 0.010])
        m2 = robo.move_to([float(v) for v in tgt], -1.0, arm=0, step_clip=0.05, max_steps=3)
        rep("carry to goal", m2, 0)
    print("END done", robo.done, "obj", tuple(round(v,3) for v in robo.state(0).object_pos),
          "goal_dist", round(robo.state(0).goal_dist,4), "holding", robo.state(0).holding,
          "step", robo.state(0).step, "left", robo.state(0).steps_left)