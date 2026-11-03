s = robo.state()
u = 0.01 * s.world_scale
ag = np.array(s.achieved_goal); tip = np.array(s.tip_pos); dg = np.array(s.desired_goal)
print('before carry: tip', np.round(tip,4), 'achieved', np.round(ag,4), 'goal', np.round(dg,4), 'goal_dist', round(s.goal_dist,4))
print('object-tip offset', np.round(ag - tip, 5))
# rigid-hold offset correction: drive tip so that achieved_goal hits desired_goal
target = dg - (ag - tip)
print('carry target', np.round(target,4), 'dist', round(float(np.linalg.norm(target-tip)),4), 'steps_left', s.steps_left)
r = robo.move_to(target.tolist(), gripper=-1.0, step_clip=0.7*u)
s2 = robo.state()
print('carry reached', r.reached, 'dist', round(r.final_dist,4), 'steps', r.steps_used, 'left', s2.steps_left)
print('after carry: achieved', np.round(s2.achieved_goal,4), 'goal_dist', round(s2.goal_dist,5), 'holding', s2.holding, 'term', s2.terminated)