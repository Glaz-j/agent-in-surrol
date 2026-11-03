import math
u = 0.01*robo.world_scale

s1 = robo.state(1)
g1 = list(s1.grasp_point)
print('pre-close tip', [round(v,4) for v in s1.tip_pos], 'grasp1', [round(v,4) for v in g1], 'obj', [round(v,4) for v in s1.object_pos])

gr = robo.set_gripper(True, arm=1, steps=3)
print('close: jaw', round(gr.jaw_opening_start,3), '->', round(gr.jaw_opening_final,3),
      'blocked', gr.jaws_blocked, 'constraint', gr.grasp_constraint, 'steps', gr.steps_used)

lift = [g1[0], g1[1], g1[2] + 3.0*u]
r = robo.move_to(lift, -1.0, arm=1, step_clip=1.0*u, max_steps=5)
print('lift: reached', r.reached, 'steps', r.steps_used, 'dist', round(r.final_dist,4), 'final', [round(v,4) for v in r.final_xyz])

s0 = robo.state(0); s1 = robo.state(1)
print('holding1', s1.holding, 'jaw1', round(s1.jaw_opening,3), 'obj', [round(v,4) for v in s1.object_pos])
print('grasp0', [round(v,4) for v in s0.grasp_point], 'grasp1', [round(v,4) for v in s1.grasp_point])
print('yaw0', round(s0.object_yaw,4), 'yaw1', round(s1.object_yaw,4), 'place', [round(v,4) for v in s0.place_point])
print('goal_dist', round(s1.goal_dist,4), 'steps_left', s1.steps_left)