st = robo.state()
if not (st.success or st.terminated or st.truncated or st.lost):
    if st.mode == "move":
        robo.move_to(
            list(st.desired_goal),
            step_clip=0.01 * st.world_scale,
            tol=0.2 * st.success_radius,
            max_steps=min(50, st.steps_left),
        )