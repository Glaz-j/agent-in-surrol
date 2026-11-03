import math
u = 0.01 * robo.world_scale
s0 = robo.state(0); s1 = robo.state(1)
G0 = list(s0.grasp_point); G1 = list(s1.grasp_point)
P  = list(s0.place_point)
yaw0, yaw1 = s0.object_yaw, s1.object_yaw

def best_yaw(current, obj_yaw):
    cands = [obj_yaw + k*math.pi for k in range(-4,5)]
    return min(cands, key=lambda c: abs(math.atan2(math.sin(c-current), math.cos(c-current))))

ty0 = best_yaw(s0.tip_euler[2], yaw0)
ty1 = best_yaw(s1.tip_euler[2], yaw1)
print("u",u,"G0",G0,"G1",G1,"P",P,"yaw0",yaw0,"yaw1",yaw1,"ty0",ty0,"ty1",ty1)

# Phase 1: psm2 -> hover above its grip site; psm1 -> pre-position on its side at hover height
m = robo.move_to_both([G0[0], 0.10, 3.720], +1.0,
                      [G1[0], G1[1], G1[2] + 2.5*u], +1.0,
                      target_angle0=ty0, target_angle1=ty1,
                      step_clip=1.0*u, max_steps=12)
print("p1 arm0:", m.first.reached, m.first.final_dist, m.first.steps_used, "angle", m.first.final_angle, m.first.angle_reached)
print("p1 arm1:", m.second.reached, m.second.final_dist, m.second.steps_used, "angle", m.second.final_angle, m.second.angle_reached)
a0, a1 = robo.state(0), robo.state(1)
print("arm0 tip", a0.tip_pos, "yaw", a0.tip_euler[2], "jaw", a0.jaw_opening)
print("arm1 tip", a1.tip_pos, "yaw", a1.tip_euler[2], "jaw", a1.jaw_opening, "steps_left", a1.steps_left)