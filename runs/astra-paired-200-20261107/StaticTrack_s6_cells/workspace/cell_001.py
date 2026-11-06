st = robo.state()
print(st)
print(robo.track(steps=st.steps_left, tol_px=0.6))