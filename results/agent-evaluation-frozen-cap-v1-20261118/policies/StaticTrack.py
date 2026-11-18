st = robo.state()
if st.mode == "track" and not (
    st.success or st.terminated or st.truncated or st.lost
):
    robo.track(steps=min(50, st.steps_left), tol_px=0.6)