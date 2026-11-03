s = robo.state()
u = 0.01 * s.world_scale
p = list(s.place_point)
print('pre-transport tip', s.tip_pos, 'goal_dist', round(s.goal_dist,4), 'left', s.steps_left)

tr = robo.move_to([p[0], p[1], p[2]], gripper=-1.0, step_clip=0.7*u, max_steps=15)
st = robo.state()
print('transport', tr.reached, round(tr.final_dist,4), tr.steps_used, 'term', tr.terminated, 'holding', st.holding, 'goal_dist', round(st.goal_dist,4), 'left', st.steps_left)

if not robo.done and not tr.truncated:
    rel = robo.set_gripper(False, steps=6)
    st = robo.state()
    print('release', 'term', rel.terminated, 'goal_dist', round(st.goal_dist,4), 'holding', st.holding, 'left', st.steps_left)

st = robo.state()
print('FINAL done', robo.done, 'success', st.success, 'goal_dist', round(st.goal_dist,4), 'step', st.step)