s0 = robo.state(arm=0)
s1 = robo.state(arm=1)
u = 0.01*s0.world_scale
pitch = -math.pi/6
p0 = list(s0.grasp_point)
p1 = list(s1.grasp_point)
p1[2] += 0.16*u
pair = robo.move_to_both(p0, -1, p1, 1, target_angle0=pitch, target_angle1=pitch, step_clip=0.5*u, max_steps=15)
r = pair.first