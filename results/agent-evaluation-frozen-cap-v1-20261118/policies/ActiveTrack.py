st = robo.state()
if st.mode == "track" and st.steps_left > 0 and not (st.lost or st.terminated or st.truncated):
    result = robo.track(steps=st.steps_left, target_ndc=[0.0, 0.0])
    print("Steps used:", result.steps_used,
          "Steps remaining:", result.steps_left,
          "Target lost:", result.lost,
          "Mean error (px):", result.mean_px,
          "Final error (px):", result.final_px)