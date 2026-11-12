st = robo.state()
if st.mode == 'move' and not st.terminated and not st.truncated and st.steps_left > 0:
    result = robo.move_to(list(st.desired_goal), step_clip=0.01 * st.world_scale, tol=0.2 * st.success_radius, max_steps=min(40, st.steps_left))
    print(result)
