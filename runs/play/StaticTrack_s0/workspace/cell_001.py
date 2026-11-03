st = robo.state()
print(st.mode, st.steps_left, st.image_err_px, st.success)
r = robo.track(steps=st.steps_left, tol_px=0.6)
print(r)