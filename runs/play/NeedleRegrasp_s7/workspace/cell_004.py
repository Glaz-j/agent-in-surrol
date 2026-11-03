b = robo.state(1); a = robo.state(0)
gB = tuple(b.grasp_point)
tgt = [gB[0] + 0.004, gB[1], gB[2]]
print("descend target", tuple(round(v,5) for v in tgt), "from", tuple(round(v,5) for v in b.tip_pos), "jaw", round(b.jaw_opening,3))
r1 = robo.move_to(tgt, +1.0, arm=1, target_pitch=-0.5236, step_clip=0.5*u, max_steps=8)
print("descent: reached", r1.reached, "dist", round(r1.final_dist,5), "steps", r1.steps_used,
      "angle_reached", r1.angle_reached, "pitch", round(r1.final_angle,4), "err", round(r1.angle_error,4))
b = robo.state(1)
print("tip1 now", tuple(round(v,4) for v in b.tip_pos), "euler", tuple(round(v,4) for v in b.tip_euler), "jaw", round(b.jaw_opening,3))
print("achieved", tuple(round(v,4) for v in b.achieved_goal), "-> tip1-ach", tuple(round(v-w,4) for v,w in zip(b.tip_pos, b.achieved_goal)))
gr = robo.set_gripper(True, arm=1, steps=4)
print("close: jaw", round(gr.jaw_opening_start,4), "->", round(gr.jaw_opening_final,4),
      "blocked", gr.jaws_blocked, "constraint", gr.grasp_constraint, "steps", gr.steps_used)
b = robo.state(1); a = robo.state(0)
print("step", a.step, "left", a.steps_left, "psm1 holding", a.holding, "psm2 holding", b.holding)
print("achieved", tuple(round(v,4) for v in b.achieved_goal), "goal_dist", round(b.goal_dist,5))