u = 0.01*robo.world_scale
s0 = robo.state(0)
place = tuple(s0.place_point)
park = (2.926, -0.225, 3.700)
print("place", place, "park", park)
try:
    r = robo.move_to_both(list(place), -1.0, list(park), +1.0, step_clip=0.8*u, tol=0.002, max_steps=13)
    print("arm0 reached=%s dist=%.4f steps=%d term=%s trunc=%s" % (r.first.reached, r.first.final_dist, r.first.steps_used, r.first.terminated, r.first.truncated))
    print("arm1 reached=%s dist=%.4f steps=%d term=%s" % (r.second.reached, r.second.final_dist, r.second.steps_used, r.second.terminated))
except BaseException as e:
    print("EXC during move:", type(e).__name__, e)
show("T1")
s0 = robo.state(0); s1 = robo.state(1)
print("holding0", s0.holding, "holding1", s1.holding, "done", robo.done)