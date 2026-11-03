s = robo.state()
u = 0.01 * s.world_scale
place = list(s.place_point)
desired = list(s.desired_goal)
print("PRE  tip", [round(v,4) for v in s.tip_pos], "obj", s.object_pos, "ach", [round(v,4) for v in s.achieved_goal],
      "desired", desired, "place", [round(v,4) for v in place], "steps_left", s.steps_left)

m2 = robo.move_to([place[0], place[1], s.tip_pos[2]], -1.0, step_clip=0.8*u, max_steps=12)
print("CARRY", "reached", m2.reached, "dist", round(m2.final_dist,4), "steps", m2.steps_used,
      "final", [round(v,4) for v in m2.final_xyz])

s2 = robo.state()
ach = [float(v) for v in s2.achieved_goal]
ex, ey = desired[0]-ach[0], desired[1]-ach[1]
print("POST-CARRY ach", [round(v,4) for v in ach], "err_xy", round(ex,4), round(ey,4),
      "goal_dist", round(s2.goal_dist,4), "holding", s2.holding, "steps_left", s2.steps_left)

if s2.holding and (abs(ex) > 0.004 or abs(ey) > 0.004):
    tgt = [s2.tip_pos[0]+ex, s2.tip_pos[1]+ey, s2.tip_pos[2]]
    mc = robo.move_to(tgt, -1.0, step_clip=0.4*u, max_steps=6)
    print("CORR", "reached", mc.reached, "dist", round(mc.final_dist,4), "steps", mc.steps_used,
          "final", [round(v,4) for v in mc.final_xyz])
    s3 = robo.state()
    print("POST-CORR ach", [round(v,4) for v in s3.achieved_goal], "goal_dist", round(s3.goal_dist,4),
          "steps_left", s3.steps_left)

gr2 = robo.set_gripper(False, steps=6)
s4 = robo.state()
print("RELEASE success", s4.success, "terminated", s4.terminated, "goal_dist", round(s4.goal_dist,4),
      "ach", [round(v,4) for v in s4.achieved_goal], "obj", s4.object_pos,
      "holding", s4.holding, "steps_left", s4.steps_left, "step", s4.step)