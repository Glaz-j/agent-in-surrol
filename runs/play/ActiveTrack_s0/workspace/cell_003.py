st = robo.state()
print("done:", robo.done, "| lost:", st.lost, "| in_view:", st.in_view, "| err_px:", st.image_err_px, "| steps_left:", st.steps_left, "| truncated:", st.truncated)