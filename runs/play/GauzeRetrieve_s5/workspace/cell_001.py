s = robo.state()
u = 0.01 * s.world_scale
g = list(s.grasp_point)
p = list(s.place_point)
print('task', robo.task, 'scale', s.world_scale, 'u', u)
print('step0', s.step, 'tip', s.tip_pos, 'grasp', g, 'place', p, 'goal', s.desired_goal, 'obj', s.object_pos, 'yaw', s.object_yaw, 'left', s.steps_left)

hover = [g[0], g[1], g[2] + 2.5*u]
m = robo.move_to(hover, gripper=1.0, step_clip=0.8*u, max_steps=15)
print('hover', m.reached, round(m.final_dist,4), m.steps_used, 'term', m.terminated, 'left', robo.state().steps_left)

if not robo.done and not m.truncated:
    d = robo.move_to(g, gripper=1.0, step_clip=0.3*u, max_steps=12)
    print('descend', d.reached, round(d.final_dist,4), d.steps_used, 'term', d.terminated, 'left', robo.state().steps_left)

if not robo.done:
    gr = robo.set_gripper(True, steps=4)
    print('close', round(gr.jaw_opening_start,3), round(gr.jaw_opening_final,3), 'blocked', gr.jaws_blocked, 'constraint', gr.grasp_constraint, 'term', gr.terminated)

if not robo.done:
    lift = robo.move_to([g[0], g[1], g[2] + 3.5*u], gripper=-1.0, step_clip=0.5*u, max_steps=12)
    st = robo.state()
    print('lift', lift.reached, round(lift.final_dist,4), lift.steps_used, 'holding', st.holding, 'goal_dist', round(st.goal_dist,4), 'left', st.steps_left)