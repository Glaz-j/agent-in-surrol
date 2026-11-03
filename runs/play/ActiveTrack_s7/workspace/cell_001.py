st = robo.state()
print(st)
res = robo.track(steps=st.steps_left, tol_px=1.0)
print(res)