s0 = robo.state(0); s1 = robo.state(1)
def show(s, n):
    print(n, {k: getattr(s, k) for k in ['step','steps_left','tip_pos','tip_euler','jaw_opening','object_pos','object_yaw','grasp_point','achieved_goal','desired_goal','goal_dist','holding','place_point','success','truncated']})
show(s0, 'A0')
show(s1, 'A1')
print('task=', robo.task, 'world_scale=', robo.world_scale, 'n_arms=', robo.n_arms)
u = 0.01 * robo.world_scale
print('u =', u, ' max step_clip =', 0.01*robo.world_scale)