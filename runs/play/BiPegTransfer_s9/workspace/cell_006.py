s0 = robo.state(0)
u = 0.01 * robo.world_scale
pp = s0.place_point
tgt = [pp[0], pp[1], 3.72]
print("place_point", [round(v,4) for v in pp], "target", [round(v,4) for v in tgt], "steps_left", s0.steps_left)
r = robo.move_to(tgt, gripper=-1.0, arm=0, step_clip=0.7*u, max_steps=6, tol=0.002)
print("P10 carry:", r.reached, "dist", round(r.final_dist,4), "steps", r.steps_used,
      "final", [round(v,4) for v in r.final_xyz], "terminated", r.terminated)
s0 = robo.state(0)
print("after carry: hold0", s0.holding, "obj", [round(v,4) for v in s0.object_pos],
      "goal_dist", round(s0.goal_dist,4), "steps_left", s0.steps_left)
if r.final_dist < 0.02:
    g = robo.set_gripper(False, arm=0, steps=6)
    print("P11 release steps", g.steps_used, "terminated", g.terminated)
    s0 = robo.state(0)
    print("after release: obj", [round(v,4) for v in s0.object_pos],
          "desired", [round(v,4) for v in s0.desired_goal],
          "goal_dist", round(s0.goal_dist,4), "success", s0.success,
          "steps_left", s0.steps_left, "done", robo.done)