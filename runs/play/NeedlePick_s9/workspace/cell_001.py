s = robo.state()
u = 0.01 * s.world_scale
g = s.grasp_point
print("init state:", s)
print("u =", u)
print("grasp:", g, "object_yaw:", s.object_yaw, "tip_yaw:", s.tip_euler[2])
# jaw-axis alignment check: difference modulo pi
dyaw = (s.tip_euler[2] - s.object_yaw)
import math
w = (dyaw + math.pi/2) % math.pi - math.pi/2
print("yaw diff raw:", dyaw, "mod pi:", w, "deg:", math.degrees(w))
hover = [g[0], g[1], g[2] + 2.5*u]
print("hover target:", hover)