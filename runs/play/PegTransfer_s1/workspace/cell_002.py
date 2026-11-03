import math
def fmt(m): return f"reached={m.reached} dist={m.final_dist:.4f} steps={m.steps_used} final={tuple(round(v,4) for v in m.final_xyz)}"
s = robo.state(); u = 0.01*s.world_scale
g = list(s.grasp_point); p = list(s.place_point)
high_z = g[2] + 3.5*u
hover = [g[0], g[1], g[2] + 2.5*u]

r1 = robo.move_to(hover, 1.0, step_clip=1.0*u, max_steps=14)
print("1 hover:", fmt(r1))
ok = r1.reached
if ok:
    r2 = robo.move_to(g, 1.0, step_clip=0.5*u, max_steps=8)
    print("2 descend:", fmt(r2))
    ok = r2.reached
if ok:
    gr = robo.set_gripper(True, steps=4)
    print("3 close: jaw_final=%.3f blocked=%s constraint=%s" % (gr.jaw_opening_final, gr.jaws_blocked, gr.grasp_constraint))
    r3 = robo.move_to([g[0], g[1], high_z], -1.0, step_clip=0.7*u, max_steps=9)
    print("4 lift:", fmt(r3))
    s2 = robo.state()
    print("AFTER GRASP: holding=%s step=%d left=%d goal_dist=%.4f jaw=%.3f" % (s2.holding, s2.step, s2.steps_left, s2.goal_dist, s2.jaw_opening))
    print("tip now:", tuple(round(v,4) for v in s2.tip_pos), "ach:", tuple(round(v,4) for v in s2.achieved_goal))
else:
    s2 = robo.state()
    print("STALLED: step=%d left=%d tip=%s" % (s2.step, s2.steps_left, tuple(round(v,4) for v in s2.tip_pos)))