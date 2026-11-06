st = robo.state()
print(st)
print(robo.track(steps=min(50, st.steps_left), tol_px=0.6))
print(robo.state())