import math
u = 0.05
g0 = s0.grasp_point
g1 = s1.grasp_point
yaw1 = s1.object_yaw
yaw0 = s0.object_yaw + math.pi   # same grasp, already ~aligned with psm1

A1_hover = [g1[0], g1[1], g1[2] + 2.5*u]
A0_hover = [2.7577, 0.03, 3.72]
print("A1_hover", A1_hover, "A0_hover", A0_hover, "yaw1", yaw1, "yaw0", yaw0)

r = robo.move_to_both(A0_hover, 1.0, A1_hover, 1.0,
                      target_angle0=yaw0, target_angle1=yaw1,
                      step_clip=1.0*u, max_steps=20)
for nm, m in (("arm0", r.first), ("arm1", r.second)):
    print(nm, "reached", m.reached, "dist", round(m.final_dist,4), "final", tuple(round(v,4) for v in m.final_xyz),
          "steps", m.steps_used, "angle", round(m.final_angle,4), "err", round(m.angle_error,4), "ang_reached", m.angle_reached)
print("step now", robo.state(0).step, "left", robo.state(0).steps_left)