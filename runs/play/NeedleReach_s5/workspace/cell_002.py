s = robo.state()
u = 0.01 * s.world_scale
g = list(s.desired_goal)
hover = [g[0], g[1], g[2] + 2.5*u]
print("plan hover", hover, "then descend to", g)

m1 = robo.move_to(hover, gripper=1.0, step_clip=1.0*u, max_steps=20)
print("hover: reached=%s dist=%.5f steps=%d terminated=%s angle_reached=%s" %
      (m1.reached, m1.final_dist, m1.steps_used, m1.terminated, m1.angle_reached))

m2 = None
if not m1.terminated and not robo.done:
    m2 = robo.move_to(g, gripper=1.0, step_clip=0.4*u, max_steps=15)
    print("descend: reached=%s dist=%.5f steps=%d terminated=%s" %
          (m2.reached, m2.final_dist, m2.steps_used, m2.terminated))

s2 = robo.state()
print("END step=%d tip=%s goal_dist=%.5f holding=%s success=%s terminated=%s steps_left=%d" %
      (s2.step, s2.tip_pos, s2.goal_dist, s2.holding, s2.success, s2.terminated, s2.steps_left))
print("robo.done =", robo.done)