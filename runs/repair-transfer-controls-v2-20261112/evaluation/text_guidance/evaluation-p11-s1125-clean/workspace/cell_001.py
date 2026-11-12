st = robo.state()
result = robo.track(steps=min(st.steps_left, 50), tol_px=0.6)
print(result)