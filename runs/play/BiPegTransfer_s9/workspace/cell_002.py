import math
s0, s1 = robo.state(0), robo.state(1)
u = 0.01 * robo.world_scale
g0, g1 = s0.grasp_point, s1.grasp_point

# psm2 (arm1) will carry its end of the bar to y = -0.005 (inside its y<=0 limit)
CARRY_TO_Y1 = -0.005
dy = CARRY_TO_Y1 - g1[1]
LIFT = 2.5 * u
# expected arm0 grasp point after psm2's lift+carry
e0 = [g0[0], g0[1] + dy, g0[2] + LIFT]
# arm0 hover: above that handoff point, offset +0.05 in y for clearance
h0 = [e0[0], e0[1] + 0.05, 3.715]
h1 = [g1[0], g1[1], g1[2] + LIFT]
print("dy=%.4f  LIFT=%.3f" % (dy, LIFT))
print("h0", [round(v,4) for v in h0], " h1", [round(v,4) for v in h1])
r = robo.move_to_both(h0, 1.0, h1, 1.0,
                      target_angle0=s0.object_yaw, target_angle1=s1.object_yaw,
                      tol=0.002, step_clip=1.0*u, max_steps=9)
print("P1 arm0: reached", r.first.reached, "dist", round(r.first.final_dist,4), "steps", r.first.steps_used,
      "yaw", round(r.first.final_angle,3), "yaw_ok", r.first.angle_reached)
print("P1 arm1: reached", r.second.reached, "dist", round(r.second.final_dist,4), "steps", r.second.steps_used,
      "yaw", round(r.second.final_angle,3), "yaw_ok", r.second.angle_reached)
s0, s1 = robo.state(0), robo.state(1)
print("tip0", [round(v,4) for v in s0.tip_pos], "yaw0", round(s0.tip_euler[2],3),
      "| tip1", [round(v,4) for v in s1.tip_pos], "yaw1", round(s1.tip_euler[2],3),
      "| steps_left", s0.steps_left)