import math
u = 0.01 * robo.world_scale
s0 = robo.state(0); s1 = robo.state(1)
print('arm0 tip', [round(v,4) for v in s0.tip_pos], 'yaw', round(s0.tip_euler[2],4), 'jaw', round(s0.jaw_opening,3))
print('arm1 tip', [round(v,4) for v in s1.tip_pos], 'yaw', round(s1.tip_euler[2],4), 'jaw', round(s1.jaw_opening,3))
print('obj pos', [round(v,4) for v in s1.object_pos], 'yaw0', round(s0.object_yaw,4), 'yaw1', round(s1.object_yaw,4))
print('grasp0', [round(v,4) for v in s0.grasp_point], 'grasp1', [round(v,4) for v in s1.grasp_point])
print('goal_dist', round(s1.goal_dist,4), 'holding0', s0.holding, 'holding1', s1.holding, 'steps_left', s1.steps_left)
d = [s1.object_pos[i] - (2.6425, -0.2346, 3.523)[i] for i in range(3)]
print('obj moved by', [round(v,4) for v in d])
print('g0-g1', [round(s0.grasp_point[i]-s1.grasp_point[i],4) for i in range(3)])