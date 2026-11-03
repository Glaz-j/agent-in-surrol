st = robo.state()
print("mode:", st.mode, "| ndc:", st.target_ndc, "| err_px:", st.image_err_px,
      "| steps_left:", st.steps_left, "| in_view:", st.in_view, "| success:", st.success)
res = robo.track(steps=st.steps_left, tol_px=0.6)
print(res)
print("done:", robo.done)