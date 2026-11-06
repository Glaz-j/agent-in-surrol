st = robo.state()
print(robo.task)
if st.mode == 'track' and not st.terminated:
    result = robo.track(steps=st.steps_left, tol_px=0.6)
    print(result)
print(robo.state())