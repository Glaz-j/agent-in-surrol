# Phase B: psm2 descend vertically onto the bar
tgtB = [g1[0], g1[1], g1[2]]
rb = robo.move_to(tgtB, 1.0, arm=1, step_clip=0.6*u, max_steps=12)
print("B:", rb.reached, round(rb.final_dist,4), "steps", rb.steps_used, "left", robo.state().steps_left)

# Phase C: close psm2 jaws
gc = robo.set_gripper(True, arm=1, steps=3)
print("C: jaw", round(gc.jaw_opening_start,3), "->", round(gc.jaw_opening_final,3),
      "blocked", gc.jaws_blocked, "constraint", gc.grasp_constraint, "left", robo.state().steps_left)

# Phase D: lift (jaws stay closed)
tgtD = [g1[0], g1[1], g1[2] + LIFT]
rd = robo.move_to(tgtD, -1.0, arm=1, step_clip=0.7*u, max_steps=10)
sd = robo.state(1)
print("D:", rd.reached, round(rd.final_dist,4), "steps", rd.steps_used, "holding1", sd.holding, "left", sd.steps_left)
snap("afterD")

if sd.holding:
    # Phase E: carry the bar to the midline
    tgtE = [CARRY1[0], CARRY1[1], tgtD[2]]
    re_ = robo.move_to(tgtE, -1.0, arm=1, step_clip=0.7*u, max_steps=12)
    s = robo.state(1)
    print("E:", re_.reached, round(re_.final_dist,4), "steps", re_.steps_used, "holding1", s.holding, "left", s.steps_left)
    print("   live g0", tuple(round(v,4) for v in s.grasp_point), "g1", tuple(round(v,4) for v in s.grasp_point))
    print("   obj", tuple(round(v,4) for v in s.object_pos), "obj_yaw0", round(robo.state(0).object_yaw,3), "obj_yaw1", round(s.object_yaw,3))
else:
    print("!! psm2 grasp failed")
snap("afterE")