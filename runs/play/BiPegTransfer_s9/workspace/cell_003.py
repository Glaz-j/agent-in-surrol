s0, s1 = robo.state(0), robo.state(1)
u = 0.01 * robo.world_scale
gp = s1.grasp_point
tg = [gp[0], gp[1], gp[2]]
r = robo.move_to(tg, gripper=1.0, arm=1, target_yaw=s1.object_yaw, step_clip=0.5*u, max_steps=6, tol=0.001)
print("P2 descend:", r.reached, "dist", round(r.final_dist, 4), "steps", r.steps_used, "yaw_ok", r.angle_reached)
if r.reached:
    g = robo.set_gripper(True, arm=1, steps=3)
    print("P3 close: jaw", round(g.jaw_opening_start,3), "->", round(g.jaw_opening_final,3),
          "blocked", g.jaws_blocked, "constraint", g.grasp_constraint, "steps", g.steps_used)
    hi = [gp[0], gp[1], gp[2] + 2.5*u]
    r2 = robo.move_to(hi, gripper=-1.0, arm=1, step_clip=0.7*u, max_steps=5, tol=0.001)
    print("P4 lift:", r2.reached, "dist", round(r2.final_dist,4), "steps", r2.steps_used)
    s = robo.state(1)
    print("after lift: holding", s.holding, "jaw", round(s.jaw_opening,3),
          "obj", [round(v,4) for v in s.object_pos],
          "grasp1", [round(v,4) for v in s.grasp_point], "steps_left", s.steps_left)
else:
    print("DESCEND FAILED final", [round(v,4) for v in r.final_xyz], "steps_left", robo.state(0).steps_left)