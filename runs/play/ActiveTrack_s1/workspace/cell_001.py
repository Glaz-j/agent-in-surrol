st = robo.state()
print(st.mode, st.steps_left, st.target_ndc, st.image_err_px, st.in_view, st.lost, st.success)
print("task:", robo.task)