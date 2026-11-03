import math
u = 0.05
s0 = robo.state(0); s1 = robo.state(1)
print("left", s0.steps_left, "holding", s0.holding, s1.holding)
print("t0", s0.tip_pos, "yaw0", round(s0.tip_euler[2],3))
print("t1", s1.tip_pos, "yaw1", round(s1.tip_euler[2],3))
print("obj", s0.object_pos, "g0", s0.grasp_point, "g1", s1.grasp_point)
print("yaw link0", round(s0.object_yaw,3), "yaw link1", round(s1.object_yaw,3))
g = [float(v) for v in s0.grasp_point]
d = math.dist(g, [float(v) for v in s0.tip_pos])
print("dist psm1->link1", round(d,3), " = ", round(d/u,1), "u")
alpha = math.atan2(g[1]-s0.tip_pos[1], g[0]-s0.tip_pos[0])
print("lateral dir", round(math.degrees(alpha),1), "deg, dy", round(g[1]-s0.tip_pos[1],4))