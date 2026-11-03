u = 0.01 * robo.world_scale
s0 = robo.state(0); s1 = robo.state(1)
print("u =", u)
g0 = list(s0.grasp_point); g1 = list(s1.grasp_point)
hover1 = [g1[0], g1[1], g1[2] + 1.2*u]
print("drag target g0:", g0, "| psm2 hover:", hover1)
res = robo.move_to_both(g0, -1.0, hover1, 1.0, target_angle1=-0.5236, step_clip=1.0*u, max_steps=20)
print("P1 arm0:", res.first)
print("P1 arm1:", res.second)
print("after s0:", robo.state(0))
print("after s1:", robo.state(1))
print("done:", robo.done)