st = robo.state()
print(st.mode, st.eef_pos, st.desired_goal, st.goal_dist, st.success_radius, st.steps_left)
res = robo.move_to(list(st.desired_goal), step_clip=0.01 * st.world_scale,
                   tol=0.2 * st.success_radius, max_steps=40)
print(res)
st2 = robo.state()
print(st2.eef_pos, st2.goal_dist, st2.success, st2.terminated, st2.steps_left)