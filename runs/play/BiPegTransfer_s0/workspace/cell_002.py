import math
u = 0.01 * robo.world_scale

def neq(cur, tgt):
    return tgt + math.pi * round((cur - tgt) / math.pi)

s0 = robo.state(0); s1 = robo.state(1)
g1 = list(s1.grasp_point)
hover1 = [g1[0], g1[1], g1[2] + 1.0*u]
hand0 = [2.80541, 0.03, 3.72]
yaw0 = neq(s0.tip_euler[2], s0.object_yaw)
yaw1 = neq(s1.tip_euler[2], s1.object_yaw)
print('P1 targets arm0', hand0, 'yaw', yaw0, '| arm1', hover1, 'yaw', yaw1)

r1 = robo.move_to_both(hand0, 1.0, hover1, 1.0, target_angle0=yaw0, target_angle1=yaw1,
                       step_clip=1.0*u, max_steps=15)
print('P1 steps', r1.first.steps_used,
      '| arm0 reached', r1.first.reached, 'dist', round(r1.first.final_dist,4), 'ang_err', round(r1.first.angle_error,3), r1.first.angle_reached,
      '| arm1 reached', r1.second.reached, 'dist', round(r1.second.final_dist,4), 'ang_err', round(r1.second.angle_error,3), r1.second.angle_reached)
print('P1 tips', robo.state(0).tip_pos, robo.state(1).tip_pos, 'yaws', round(robo.state(0).tip_euler[2],3), round(robo.state(1).tip_euler[2],3))

r2 = robo.move_to(g1, 1.0, arm=1, step_clip=0.5*u, max_steps=8)
print('P2 arm1 descend: reached', r2.reached, 'steps', r2.steps_used, 'dist', round(r2.final_dist,4), 'final', r2.final_xyz)
print('steps_left', robo.state().steps_left)