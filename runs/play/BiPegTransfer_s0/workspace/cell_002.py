import math
u = 0.01 * robo.world_scale
s0 = robo.state(0); s1 = robo.state(1)
A1G = list(s1.grasp_point)
A0G = list(s0.grasp_point)
yaw0 = s0.object_yaw; yaw1 = s1.object_yaw
print("u", u, "A1G", A1G, "A0G", A0G, "yaw0", yaw0, "yaw1", yaw1)
H0 = [A0G[0], 0.0, 3.72]
H1 = [A1G[0], A1G[1], A1G[2] + 1.5*u]
r = robo.move_to_both(H0, 1.0, H1, 1.0, target_angle0=yaw0, target_angle1=yaw1,
                      step_clip=1.0*u, max_steps=12)
print("P1 arm0 reached", r.first.reached, "dist", round(r.first.final_dist,4),
      "steps", r.first.steps_used, "angle_ok", r.first.angle_reached, "ang", round(r.first.final_angle,3))
print("P1 arm1 reached", r.second.reached, "dist", round(r.second.final_dist,4),
      "steps", r.second.steps_used, "angle_ok", r.second.angle_reached, "ang", round(r.second.final_angle,3))
st0 = robo.state(0); st1 = robo.state(1)
print("tips", st0.tip_pos, st1.tip_pos)
print("eulers", st0.tip_euler, st1.tip_euler)
print("step", st0.step, "left", st0.steps_left)