res = robo.move_to(list(st.desired_goal), step_clip=0.01 * st.world_scale, tol=0.2 * st.success_radius, max_steps=40)
print(res)
print("done:", robo.done)
print(robo.state())