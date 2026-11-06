st = robo.state()
print(robo.task)
if not st.terminated and st.mode == 'track':
    result = robo.track(steps=st.steps_left, tol_px=0.6)
    print(result)
print(robo.state())