st = robo.state()
print(st)
if st.mode == 'track' and not st.terminated:
    result = robo.track(steps=min(st.steps_left, 50), tol_px=0.6)
    print(result)
print(robo.state())