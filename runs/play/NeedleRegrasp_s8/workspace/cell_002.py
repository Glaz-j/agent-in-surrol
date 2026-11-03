import numpy as np
u = 0.01 * robo.world_scale
s0 = robo.state(0); s1 = robo.state(1)
print("u", u)
print("tip0", s0.tip_pos, "grasp0", s0.grasp_point, "ach", s0.achieved_goal, "des", s0.desired_goal, "place", s0.place_point)
print("tip1", s1.tip_pos, "grasp1", s1.grasp_point, "obj_yaw1", s1.object_yaw)
oy = s0.object_yaw
c, sn = math.cos(oy), math.sin(oy)
def to_local(p, base):
    dx, dy, dz = p[0]-base[0], p[1]-base[1], p[2]-base[2]
    lx = c*dx + sn*dy
    ly = -sn*dx + c*dy
    return (round(lx,4), round(ly,4), round(dz,4))
base = s0.object_pos
print("base", base, "yaw", oy)
print("tip0 local", to_local(s0.tip_pos, base))
print("link1(ach) local", to_local(s0.achieved_goal, base))
print("grasp0 local", to_local(s0.grasp_point, base))
print("grasp1 local", to_local(s1.grasp_point, base))
print("des local", to_local(s0.desired_goal, base))
print("place local", to_local(s0.place_point, base))