r = robo.track(steps=robo.state().steps_left, tol_px=1.0)
print(r)
print("lost:", r.lost, "terminated:", r.terminated, "truncated:", r.truncated, "done:", robo.done)