u = 0.01*robo.world_scale
s1 = robo.state(1)
G1 = list(s1.grasp_point)
print("G1", G1, "tip1", s1.tip_pos, "yaw", s1.tip_euler[2], "objyaw1", s1.object_yaw, "left", s1.steps_left)

g = robo.set_gripper(True, arm=1, steps=3)
print("close1:", g.jaw_opening_start, "->", g.jaw_opening_final, "blocked", g.jaws_blocked, "step", robo.state(0).step)

wp = [G1[0], G1[1], G1[2] + 2.0*u]
lift = robo.move_to(wp, -1.0, arm=1, step_clip=1.0*u, max_steps=5)
s0 = robo.state(0); s1 = robo.state(1)
print("lift:", lift.reached, lift.steps_used, "dist", round(lift.final_dist,5))
print("holding1", s1.holding, "obj_pos", s0.object_pos, "objyaw0", s0.object_yaw)
print("G0", s0.grasp_point, "G1", s1.grasp_point)
print("tip1", s1.tip_pos, "left", s0.steps_left)