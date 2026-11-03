st = robo.state()
print(st.mode, st.step, st.steps_left, st.target_ndc, st.image_err_px, st.in_view)
res = robo.track(steps=st.steps_left, tol_px=0.6)
print(res)