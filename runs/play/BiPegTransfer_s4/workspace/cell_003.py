u = 0.01 * robo.world_scale
s0 = robo.state(0); s1 = robo.state(1)
G1 = list(s1.grasp_point)
print("G1", G1, "tip1", s1.tip_pos, "steps_left", s1.steps_left)

d = robo.move_to(G1, +1.0, arm=1, target_pitch=None, step_clip=0.5*u, max_steps=8) if False else None
# yaw-mode task: use target_yaw
d = robo.move_to(G1, +1.0, arm=1, target_yaw=1.57626, step_clip=0.5*u, max_steps=8)
print("descend:", d.reached, d.final_dist, d.steps_used, d.final_angle, d.angle_reached)
g = robo.set_gripper(True, arm=1, steps=3)
print("close:", g.jaw_opening_start, "->", g.jaw_opening_final, "blocked", g.jaws_blocked, "constraint", g.grasp_constraint)
lift = robo.move_to([G1[0], G1[1], G1[2] + 3.0*u], -1.0, arm=1, step_clip=0.6*u, max_steps=10)
print("lift:", lift.reached, lift.final_dist, lift.steps_used)
a0, a1 = robo.state(0), robo.state(1)
print("arm0 tip", a0.tip_pos, "yaw", a0.tip_euler[2])
print("arm1 tip", a1.tip_pos, "holding", a1.holding, "jaw", a1.jaw_opening)
print("bar: object_pos", a0.object_pos, "grasp0", a0.grasp_point, "grasp1", a1.grasp_point, "yaw0", a0.object_yaw)
print("steps_left", a1.steps_left)