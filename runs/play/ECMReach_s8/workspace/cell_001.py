st = robo.state()
print("mode:", st.mode, "| eef:", st.eef_pos, "| goal:", st.desired_goal,
      "| dist:", st.goal_dist, "| radius:", st.success_radius,
      "| steps_left:", st.steps_left, "| success:", st.success)
res = robo.move_to(list(st.desired_goal),
                   tol=0.2 * st.success_radius,
                   step_clip=1.0 * 0.01 * st.world_scale,
                   max_steps=st.steps_left)
print("reached:", res.reached, "| final_dist:", res.final_dist,
      "| steps_used:", res.steps_used, "| terminated:", res.terminated,
      "| truncated:", res.truncated)
print("done:", robo.done)