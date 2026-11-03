s0, s1 = robo.state(0), robo.state(1)
u = 0.01 * robo.world_scale
g0 = s0.grasp_point
print("target grasp0", [round(v,4) for v in g0], "object_yaw0", round(s0.object_yaw,4))
r = robo.move_to([g0[0], g0[1], g0[2]], gripper=1.0, arm=0, target_yaw=s0.object_yaw,
                 step_clip=0.4*u, max_steps=5, tol=0.001)
print("P7 descend0:", r.reached, "dist", round(r.final_dist,4), "steps", r.steps_used,
      "yaw_ok", r.angle_reached, "yaw", round(r.final_angle,3))
if r.reached:
    g = robo.set_gripper(True, arm=0, steps=3)
    print("P8 close0: jaw", round(g.jaw_opening_start,3), "->", round(g.jaw_opening_final,3),
          "blocked", g.jaws_blocked, "steps", g.steps_used)
    g2 = robo.set_gripper(False, arm=1, steps=2)
    print("P9 open1: jaw", round(g2.jaw_opening_start,3), "->", round(g2.jaw_opening_final,3),
          "steps", g2.steps_used)
    s0, s1 = robo.state(0), robo.state(1)
    print("after handoff: hold0", s0.holding, "hold1", s1.holding,
          "obj", [round(v,4) for v in s1.object_pos],
          "grasp0", [round(v,4) for v in s0.grasp_point],
          "steps_left", s0.steps_left)
else:
    print("DESCEND0 FAILED final", [round(v,4) for v in r.final_xyz], "steps_left", robo.state(0).steps_left)