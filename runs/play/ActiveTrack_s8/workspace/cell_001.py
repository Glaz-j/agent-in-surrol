st = robo.state()
print("mode:", st.mode, "steps_left:", st.steps_left, "ndc:", st.target_ndc, "err_px:", st.image_err_px, "in_view:", st.in_view)
res = robo.track(steps=st.steps_left)
print(res)