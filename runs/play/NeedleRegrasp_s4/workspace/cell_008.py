u = 0.01*robo.world_scale
s0 = robo.state(0); s1 = robo.state(1)
grab = tuple(s0.achieved_goal)
print("grab target", grab, "from", tuple(round(v,4) for v in s1.tip_pos))
r = robo.move_to(list(grab), +1.0, arm=1, target_pitch=s1.tip_euler[1], step_clip=1.0*u, tol=0.002, max_steps=3)
print("reached=%s dist=%.4f steps=%d term=%s" % (r.reached, r.final_dist, r.steps_used, r.terminated))
show("T5")