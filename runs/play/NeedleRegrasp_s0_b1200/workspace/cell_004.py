pp = robo.state(1).place_point
print('carry target', V(pp))
res = robo.move_to(list(pp), -1.0, arm=1, step_clip=0.03, max_steps=10)
print('carry reached', res.reached, 'dist', round(float(res.final_dist),4), 'steps', res.steps_used, 'final', V(res.final_xyz),
      'term', res.terminated, 'trunc', res.truncated)
s0 = robo.state(0); s1 = robo.state(1)
print('AFTER step', s1.step, 'left', s1.steps_left, 'done', robo.done)
for tag, s in (('A0', s0), ('A1', s1)):
    print(tag, 'tip', V(s.tip_pos), 'jaw', round(float(s.jaw_opening),4), 'holding', s.holding)
    print(tag, 'ach', V(s.achieved_goal), 'des', V(s.desired_goal), 'gdist', round(float(s.goal_dist),5), 'place', V(s.place_point), 'success', s.success, 'trunc', s.truncated)
print('off1', V([s1.tip_pos[i]-s0.achieved_goal[i] for i in range(3)]))