a = robo.state(0); b = robo.state(1)
gA = tuple(a.grasp_point)
retreat = [gA[0] - 0.08, gA[1], gA[2]]
print("psm1 retreat to", tuple(round(v,4) for v in retreat), "from", tuple(round(v,4) for v in a.tip_pos))
r2 = robo.move_to(retreat, +1.0, arm=0, step_clip=0.8*u, max_steps=6)
print("retreat: reached", r2.reached, "dist", round(r2.final_dist,5), "steps", r2.steps_used)
a = robo.state(0); b = robo.state(1)
print("after retreat: psm1 hold", a.holding, "jaw0", round(a.jaw_opening,3), "| psm2 hold", b.holding, "jaw1", round(b.jaw_opening,3))
print("  achieved", tuple(round(v,4) for v in b.achieved_goal), "goal_dist", round(b.goal_dist,5), "step", a.step, "left", a.steps_left)
if not b.holding:
    t = [b.tip_pos[0], b.tip_pos[1], min(b.tip_pos[2] + 0.045, 3.72)]
    r3 = robo.move_to(t, -1.0, arm=1, target_pitch=-0.5236, step_clip=0.5*u, max_steps=6)
    print("lift: reached", r3.reached, "dist", round(r3.final_dist,5), "steps", r3.steps_used, "angle_reached", r3.angle_reached)
    a = robo.state(0); b = robo.state(1)
    print("after lift: psm2 hold", b.holding, "psm1 hold", a.holding)
    print("  tip1", tuple(round(v,4) for v in b.tip_pos), "achieved", tuple(round(v,4) for v in b.achieved_goal),
          "goal_dist", round(b.goal_dist,5), "step", a.step, "left", a.steps_left, "term", a.terminated)