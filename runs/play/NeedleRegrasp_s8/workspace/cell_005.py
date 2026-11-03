u = 0.01*robo.world_scale
s0 = robo.state(0); s1 = robo.state(1)
print("step", s0.step, "left", s0.steps_left, "gdist", round(s0.goal_dist,4))
for s in (s0,s1):
    print("ARM", s.arm, "tip", tuple(round(v,4) for v in s.tip_pos), "euler", tuple(round(v,3) for v in s.tip_euler), "jaw", round(s.jaw_opening,3), "holding", s.holding)
    print("   grasp", None if s.grasp_point is None else tuple(round(v,4) for v in s.grasp_point))
print("obj", tuple(round(v,4) for v in s0.object_pos), "yaw", round(s0.object_yaw,4))
print("ach", tuple(round(v,4) for v in s0.achieved_goal), "des", tuple(round(v,4) for v in s0.desired_goal), "place", tuple(round(v,4) for v in s0.place_point))
oy = s0.object_yaw; c, sn = math.cos(oy), math.sin(oy)
def to_local(p, base):
    dx, dy, dz = p[0]-base[0], p[1]-base[1], p[2]-base[2]
    return (round(c*dx + sn*dy,4), round(-sn*dx + c*dy,4), round(dz,4))
base = s0.object_pos
print("tip0 local", to_local(s0.tip_pos, base))
print("tip1 local", to_local(s1.tip_pos, base))
print("ach local", to_local(s0.achieved_goal, base))
print("grasp0 local", to_local(s0.grasp_point, base))
print("grasp1 local", to_local(s1.grasp_point, base))
print("des local", to_local(s0.desired_goal, base))
print("place local", to_local(s0.place_point, base))