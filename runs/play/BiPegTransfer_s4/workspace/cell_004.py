u = 0.01*robo.world_scale
s1 = robo.state(1)
G1n = list(s1.grasp_point); y1n = s1.object_yaw
print("pre: G1n", G1n, "y1n", y1n, "tip", s1.tip_pos, "yaw", s1.tip_euler[2], "jaw", s1.jaw_opening, "left", s1.steps_left)

r = robo.move_to(list(s1.tip_pos), +1.0, arm=1, target_yaw=y1n, step_clip=0.6*u, max_steps=4)
print("rot:", r.reached, r.steps_used, r.final_angle, r.angle_error, r.angle_reached, r.rot_kind)
a = robo.state(1)
print("after rot: tip", a.tip_pos, "yaw", a.tip_euler[2], "jaw", a.jaw_opening, "left", a.steps_left)

if r.angle_reached:
    d = robo.move_to(G1n, +1.0, arm=1, step_clip=0.8*u, max_steps=6)
    b = robo.state(1)
    print("desc:", d.reached, d.steps_used, round(d.final_dist,5), "yaw_now", b.tip_euler[2], "left", b.steps_left)