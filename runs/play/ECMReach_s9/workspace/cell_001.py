st = robo.state()
print("mode:", st.mode, "| eef:", st.eef_pos, "| goal:", st.desired_goal)
print("goal_dist:", st.goal_dist, "| success_radius:", st.success_radius, "| steps_left:", st.steps_left)
if st.mode == "move" and not st.terminated:
    res = robo.move_to(list(st.desired_goal),
                       step_clip=0.01 * st.world_scale,
                       tol=0.2 * st.success_radius,
                       max_steps=40)
    print(res)
print("done:", robo.done)
st2 = robo.state()
print("final eef:", st2.eef_pos, "| goal_dist:", st2.goal_dist, "| terminated:", st2.terminated)