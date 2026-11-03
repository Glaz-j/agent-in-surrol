u = 0.01*robo.world_scale
s0 = robo.state(0); s1 = robo.state(1)
g = s1.grasp_point
print("grasp1 now", g)
hx, hy, hz = g[0]+0.004, g[1], g[2]+0.008
m1 = robo.move_to([hx,hy,hz], 1.0, arm=1, target_pitch=-0.5236, step_clip=1.0*u, max_steps=10)
print("hover reached", m1.reached, "dist", round(m1.final_dist,4), "steps", m1.steps_used, "ang_err", round(m1.angle_error,3), "ang_reached", m1.angle_reached, "final_angle", round(m1.final_angle,3))
s1a = robo.state(1)
print("after hover tip1", s1a.tip_pos, "pitch", round(s1a.tip_euler[1],3), "grasp1", s1a.grasp_point, "step", s1a.step)
m2 = robo.move_to([g[0]+0.004, g[1], g[2]], 1.0, arm=1, target_pitch=-0.5236, step_clip=0.3*u, max_steps=6)
print("desc reached", m2.reached, "dist", round(m2.final_dist,4), "steps", m2.steps_used, "angle_err", round(m2.angle_error,3), "angle_reached", m2.angle_reached)
s1b = robo.state(1); s0b = robo.state(0)
print("after desc tip1", s1b.tip_pos, "pitch", round(s1b.tip_euler[1],3), "jaw1", round(s1b.jaw_opening,3))
print("grasp1", s1b.grasp_point, "holding1", s1b.holding)
print("tip0", s0b.tip_pos, "holding0", s0b.holding, "ach", s0b.achieved_goal, "step", s0b.step, "left", s0b.steps_left)