s0 = robo.state(0); s1 = robo.state(1)
p = s0.place_point
print('start tip0', s0.tip_pos, 'place', p, 'goal_dist', s0.goal_dist, 'holding', s0.holding)
# Arm0 drags the needle toward place_point at max speed; arm1 lifts clear of the needle path and opens.
r = robo.move_to_both(list(p), -1.0,
                      [s1.tip_pos[0], s1.tip_pos[1], s1.tip_pos[2] + 0.06], +1.0,
                      step_clip=0.05, max_steps=11, tol=0.004)
print('arm0 reached', r.first.reached, 'final', r.first.final_xyz, 'dist', r.first.final_dist, 'steps', r.first.steps_used)
print('arm1 reached', r.second.reached, 'final', r.second.final_xyz)
print('terminated', r.first.terminated, 'truncated', r.first.truncated, 'done', robo.done)
s0 = robo.state(0); s1 = robo.state(1)
print('after: tip0', s0.tip_pos, 'achieved', s0.achieved_goal, 'goal_dist', s0.goal_dist, 'holding0', s0.holding)
print('arm1 tip', s1.tip_pos, 'jaw', s1.jaw_opening, 'grasp1', s1.grasp_point)
print('steps_left', s0.steps_left)