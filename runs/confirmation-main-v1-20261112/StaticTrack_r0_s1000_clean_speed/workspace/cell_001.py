st = robo.state()
print(st)
print(robo.track(steps=min(st.steps_left, 50), tol_px=0.6))