s = robo.state()
u = 0.01 * s.world_scale
g = list(s.grasp_point)
p = list(s.place_point or s.desired_goal)
print('TASK', robo.task, '| u', u, '| world_scale', s.world_scale, '| steps_left', s.steps_left)
print('tip', s.tip_pos, 'euler', s.tip_euler, 'jaw', s.jaw_opening)
print('grasp', g, 'place', p, 'desired', s.desired_goal, 'obj_yaw', s.object_yaw)
print('object_pos', s.object_pos, 'goal_dist', s.goal_dist, 'holding', s.holding)

# Phase 1: hover above grasp point (jaws open)
r1 = robo.move_to([g[0], g[1], g[2] + 2.5*u], gripper=1.0, step_clip=0.8*u)
print('hover reached', r1.reached, 'dist', round(r1.final_dist, 4), 'steps', r1.steps_used, 'left', robo.state().steps_left)

# Phase 2: slow vertical descent onto the grasp point
r2 = robo.move_to([g[0], g[1], g[2]], gripper=1.0, step_clip=0.4*u)
print('desc  reached', r2.reached, 'dist', round(r2.final_dist, 4), 'steps', r2.steps_used, 'left', robo.state().steps_left)

# Phase 3: close jaws
gr = robo.set_gripper(True, steps=4)
print('grip jaw_start', round(gr.jaw_opening_start, 3), 'jaw_final', round(gr.jaw_opening_final, 3),
      'blocked', gr.jaws_blocked, 'constraint', gr.grasp_constraint)

# Phase 4: lift straight up (gripper held closed)
r3 = robo.move_to([g[0], g[1], g[2] + 3.5*u], gripper=-1.0)
s2 = robo.state()
print('lift  reached', r3.reached, 'dist', round(r3.final_dist, 4), 'steps', r3.steps_used, 'left', s2.steps_left)
print('holding', s2.holding, '| obj', s2.object_pos, '| goal_dist', round(s2.goal_dist, 4), '| term', s2.terminated)