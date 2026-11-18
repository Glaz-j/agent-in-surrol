def correct_view_rotation():
    st = robo.state()
    if st.success or st.terminated or st.truncated or st.lost:
        return
    if st.mode != "roll":
        return

    stop_step = st.step + min(50, st.steps_left)
    probe_deg = 6.0 if st.roll_deg <= 79.0 else -6.0
    robo.roll_by(probe_deg, max_steps=min(6, stop_step - st.step))

    after = robo.state()
    if after.success or after.terminated or after.truncated:
        return

    delta_roll = after.roll_deg - st.roll_deg
    delta_mis = math.degrees(
        math.atan2(
            math.sin(after.misorientation - st.misorientation),
            math.cos(after.misorientation - st.misorientation),
        )
    )
    slope = delta_mis / delta_roll if abs(delta_roll) > 1e-6 else -1.0
    if not math.isfinite(slope) or not (-1.5 < slope < -0.5):
        slope = -1.0

    for _ in range(3):
        st = robo.state()
        remaining = min(st.steps_left, stop_step - st.step)
        if st.success or st.terminated or st.truncated or st.lost or remaining <= 0:
            return

        target = st.roll_deg - math.degrees(st.misorientation) / slope
        target = max(-85.0, min(85.0, target))
        result = robo.roll_to(
            target,
            tol_deg=0.05,
            max_steps=remaining,
        )
        if result.terminated or result.truncated or result.steps_used == 0:
            return

correct_view_rotation()