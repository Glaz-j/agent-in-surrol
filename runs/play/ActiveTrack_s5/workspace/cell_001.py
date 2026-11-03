st = robo.state()
print("mode:", st.mode, "| steps_left:", st.steps_left, "| in_view:", st.in_view,
      "| ndc:", st.target_ndc, "| err_px:", st.image_err_px, "| lost:", st.lost)

res = robo.track(steps=st.steps_left, tol_px=1.0)
print(res)

st2 = robo.state()
print("after -> step:", st2.step, "| steps_left:", st2.steps_left,
      "| in_view:", st2.in_view, "| ndc:", st2.target_ndc,
      "| err_px:", st2.image_err_px, "| lost:", st2.lost,
      "| success:", st2.success, "| truncated:", st2.truncated)