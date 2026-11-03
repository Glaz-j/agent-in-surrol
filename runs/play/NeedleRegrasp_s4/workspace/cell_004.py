u = 0.01*robo.world_scale
s0 = robo.state(0); s1 = robo.state(1)
G1 = tuple(s1.grasp_point)
pitch_ref = s0.tip_euler[1]
hover1 = (G1[0], G1[1], G1[2] + 0.6*u)
print("G1", G1, "pitch_ref", round(pitch_ref,4), "hover1", hover1, "tip1 now", s1.tip_pos)
r = robo.move_to(list(hover1), +1.0, arm=1, target_pitch=pitch_ref, step_clip=0.8*u, tol=0.002, max_steps=9)
print("APPROACH reached=%s dist=%.4f steps=%d ang=%.4f ang_err=%.4f ang_reached=%s term=%s" % (r.reached, r.final_dist, r.steps_used, r.final_angle, r.angle_error, r.angle_reached, r.terminated))
show("T2")