st = robo.state()
print("mode:", st.mode, "steps_left:", st.steps_left)
print("eef:", st.eef_pos)
print("desired:", st.desired_goal)
print("goal_dist:", st.goal_dist, "success_radius:", st.success_radius)
res = robo.move_to(list(st.desired_goal), tol=0.2 * st.success_radius,
                   step_clip=0.01 * st.world_scale, max_steps=40)
print(res)