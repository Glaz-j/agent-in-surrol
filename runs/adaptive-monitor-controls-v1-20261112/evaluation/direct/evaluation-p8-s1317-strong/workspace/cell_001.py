s0 = robo.state(arm=0)
s1 = robo.state(arm=1)
u = 0.01*s1.world_scale
g0 = list(s0.grasp_point)
g1 = list(s1.grasp_point)
high = g1[2]+3*u
center_y = 0.5*(s0.tip_pos[1]+s1.tip_pos[1])
shift_y = center_y-0.5*(g0[1]+g1[1])
handoff_y = g1[1]+shift_y
hover0 = [g0[0], g0[1]+shift_y, g0[2]+3.5*u]
hover1 = [g1[0], g1[1], g1[2]+2*u]
pair = robo.move_to_both(hover0, 1, hover1, 1, target_angle0=s0.object_yaw+math.pi, target_angle1=s1.object_yaw, step_clip=u, max_steps=8)
r = pair.first