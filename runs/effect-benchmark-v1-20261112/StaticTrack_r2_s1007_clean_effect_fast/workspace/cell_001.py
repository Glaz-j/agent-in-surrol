st = robo.state()
print(st)
if not st.terminated and st.mode == 'track':
    print(robo.track(steps=min(50, st.steps_left), tol_px=0.6))
print(robo.state())