s0 = robo.state(0); s1 = robo.state(1)
gA = tuple(s0.grasp_point)   # psm1 handoff tip target
gB = tuple(s1.grasp_point)   # psm2 grasp point (tip target)
off = 0.004
hover = (gB[0] + off, gB[1], gB[2] + 0.045)
print("gA", tuple(round(v,5) for v in gA), "gB", tuple(round(v,5) for v in gB), "hover", tuple(round(v,5) for v in hover))
print("tip0", tuple(round(v,5) for v in s0.tip_pos), "tip1", tuple(round(v,5) for v in s1.tip_pos))
r = robo.move_to_both(list(gA), -1.0, list(hover), +1.0,
                      target_angle1=-0.5236,
                      step_clip=0.7*u, max_steps=12)
print("A first : reached", r.first.reached, "dist", round(r.first.final_dist,4), "steps", r.first.steps_used,
      "angle_reached", r.first.angle_reached, "angle", round(r.first.final_angle,4), r.first.rot_kind)
print("A second: reached", r.second.reached, "dist", round(r.second.final_dist,4), "steps", r.second.steps_used,
      "angle_reached", r.second.angle_reached, "angle", round(r.second.final_angle,4), r.second.rot_kind, "err", round(r.second.angle_error,4))
a = robo.state(0); b = robo.state(1)
print("after A: step", a.step, "left", a.steps_left, "terminated", a.terminated)
print(" tip0", tuple(round(v,4) for v in a.tip_pos), "euler", tuple(round(v,4) for v in a.tip_euler), "hold", a.holding, "jaw", round(a.jaw_opening,3))
print(" tip1", tuple(round(v,4) for v in b.tip_pos), "euler", tuple(round(v,4) for v in b.tip_euler), "hold", b.holding, "jaw", round(b.jaw_opening,3))
print(" achieved", tuple(round(v,4) for v in a.achieved_goal), "grasp1", tuple(round(v,4) for v in b.grasp_point))
print(" d(tip0,gA)", tuple(round(v-w,4) for v,w in zip(a.tip_pos,gA)), " d(ach,grasp1)", tuple(round(v-w,4) for v,w in zip(a.achieved_goal,b.grasp_point)))
print(" goal_dist", round(a.goal_dist,5))