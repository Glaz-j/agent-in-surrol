s = robo.state()
u = 0.01 * s.world_scale
p = tuple(s.place_point)
t = s.tip_pos
ach = s.achieved_goal
off = (ach[0]-t[0], ach[1]-t[1], ach[2]-t[2])
print("BEFORE", s.tip_pos, s.achieved_goal, "goal_dist", round(s.goal_dist,4), "steps_left", s.steps_left, "offset", tuple(round(v,4) for v in off))
try:
    m1 = robo.move_to([p[0]-off[0], p[1]-off[1], t[2]], -1.0, step_clip=0.8*u, tol=0.002, max_steps=6)
    print("TRANS reached", m1.reached, "dist", round(m1.final_dist,4), "steps", m1.steps_used, "final", m1.final_xyz, "term", m1.terminated)
    s = robo.state()
    print("S4", "tip", s.tip_pos, "ach", s.achieved_goal, "goal_dist", round(s.goal_dist,4), "steps_left", s.steps_left, "success", s.success)

    m2 = robo.move_to([p[0]-off[0], p[1]-off[1], p[2]-off[2]], -1.0, step_clip=0.5*u, tol=0.0015, max_steps=8)
    print("PLACE reached", m2.reached, "dist", round(m2.final_dist,4), "steps", m2.steps_used, "final", m2.final_xyz, "term", m2.terminated)
    s = robo.state()
    print("S5", "tip", s.tip_pos, "ach", s.achieved_goal, "goal_dist", round(s.goal_dist,5), "steps_left", s.steps_left, "success", s.success)

    if not s.success:
        gr = robo.set_gripper(False, steps=4)
        print("RELEASE steps", gr.steps_used, "term", gr.terminated)
        s = robo.state()
        print("S6", "ach", s.achieved_goal, "goal_dist", round(s.goal_dist,5), "success", s.success, "terminated", s.terminated, "steps_left", s.steps_left)
except BaseException as e:
    print("EPISODE END", type(e).__name__, e)
print("robo.done =", robo.done)