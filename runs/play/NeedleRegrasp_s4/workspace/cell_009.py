u = 0.01*robo.world_scale
s1 = robo.state(1)
print("from", tuple(round(v,4) for v in s1.tip_pos), "pitch", round(s1.tip_euler[1],4))
r = robo.move_to([2.79554, -0.04178, 3.360], +1.0, arm=1, target_pitch=0.0, step_clip=1.0*u, tol=0.002, max_steps=3)
print("reached=%s dist=%.4f steps=%d term=%s" % (r.reached, r.final_dist, r.steps_used, r.terminated))
s1 = robo.state(1)
print("now tip", tuple(round(v,4) for v in s1.tip_pos), "pitch", round(s1.tip_euler[1],4), "left", s1.steps_left, "gd", round(s1.goal_dist,4))