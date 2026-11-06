st = robo.state()
print(robo.task, st)
if not st.terminated and st.mode == 'move':
    result = robo.move_to(list(st.desired_goal), step_clip=0.01 * st.world_scale, tol=0.2 * st.success_radius, max_steps=min(40, st.steps_left))
    print(result)
print('done:', robo.done)