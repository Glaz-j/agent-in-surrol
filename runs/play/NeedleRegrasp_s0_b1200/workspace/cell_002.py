G0 = (2.8891, 0.0866, 3.6705)
G1 = (2.8839, -0.0866, 3.6751)
xoff = 0.004
hover = (G1[0]+xoff, G1[1], G1[2]+0.025)
res = robo.move_to_both(list(G0), -1.0, list(hover), 1.0,
                        target_angle0=-0.5467, target_angle1=-0.5467,
                        step_clip=0.04, max_steps=10)
for tag, m in (('A0', res.first), ('A1', res.second)):
    print(tag, 'target', V(m.target_xyz), 'final', V(m.final_xyz), 'dist', round(float(m.final_dist),4),
          'reached', m.reached, 'steps', m.steps_used, 'angle', round(float(m.final_angle),4),
          'aerr', round(float(m.angle_error),4), 'areached', m.angle_reached, m.rot_kind,
          'term', m.terminated, 'trunc', m.truncated)
s0 = robo.state(0); s1 = robo.state(1)
for tag, s in (('A0', s0), ('A1', s1)):
    print(tag, 'step', s.step, 'left', s.steps_left)
    print(tag, 'tip', V(s.tip_pos), 'euler', V(s.tip_euler), 'jaw', round(float(s.jaw_opening),4))
    print(tag, 'grasp', V(s.grasp_point), 'place', V(s.place_point))
    print(tag, 'ach', V(s.achieved_goal), 'gdist', round(float(s.goal_dist),4), 'holding', s.holding)
print('tip1-ach', V([s1.tip_pos[i]-s0.achieved_goal[i] for i in range(3)]))
print('ug', 'u', u, 'terminated', robo.done)