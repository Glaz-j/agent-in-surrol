try:
    go((G[0], G[1], G[2] + 3.5*u), -1.0, 0.4*u, 11, tag="lift")
    s1 = robo.state()
    print("LIFT holding", s1.holding, "goal_dist", round(s1.goal_dist,5), "step", s1.step, "left", s1.steps_left, "jaw", round(s1.jaw_opening,3), "achieved", tuple(round(v,4) for v in s1.achieved_goal))
    if s1.holding:
        high = G[2] + 3.5*u
        go((GOAL[0], GOAL[1], high), -1.0, 0.8*u, 8, tag="translate")
        go(GOAL, -1.0, 0.4*u, 8, tag="to_goal")
        s2 = robo.state()
        print("AT GOAL holding", s2.holding, "goal_dist", round(s2.goal_dist,5), "achieved", tuple(round(v,4) for v in s2.achieved_goal), "step", s2.step, "left", s2.steps_left)
        if not robo.done:
            gr2 = robo.set_gripper(False, steps=4)
            print("RELEASE jaw", round(gr2.jaw_opening_final,3), "terminated", gr2.terminated, "step", robo.state().step)
except BaseException as e:
    print("EXC", type(e).__name__, str(e)[:200])
print("done", robo.done)