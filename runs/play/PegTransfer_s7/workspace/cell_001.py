s0 = robo.state(0)
u = 0.01 * s0.world_scale
g = np.array(s0.grasp_point, dtype=float)
print("STATE0:", s0)
print("u=%.4f grasp=%s yaw=%.4f tip=%s euler=%s steps_left=%d" % (u, g, s0.object_yaw, s0.tip_pos, s0.tip_euler, s0.steps_left))
print("place=%s desired=%s" % (s0.place_point, s0.desired_goal))

yaw_t = s0.object_yaw
hover = [g[0], g[1], g[2] + 2.5*u]
m1 = robo.move_to(hover, gripper=1.0, target_yaw=yaw_t, step_clip=1.0*u, max_steps=20)
print("M1", m1)
s = robo.state(0)
print("after M1 step=%d tip=%s euler=%s" % (s.step, s.tip_pos, s.tip_euler))

m2 = robo.move_to([g[0], g[1], g[2]], gripper=1.0, target_yaw=yaw_t, step_clip=0.5*u, max_steps=12)
print("M2", m2)
s = robo.state(0)
print("after M2 step=%d tip=%s yaw=%.4f jaw=%.4f" % (s.step, s.tip_pos, s.tip_euler[2], s.jaw_opening))

gr = robo.set_gripper(True, steps=4)
print("GRIP", gr)

high = g[2] + 3.5*u
m3 = robo.move_to([g[0], g[1], high], gripper=-1.0, step_clip=0.6*u, max_steps=15)
s = robo.state(0)
print("M3", m3)
print("after M3 step=%d holding=%s tip=%s steps_left=%d goal_dist=%.4f jaw=%.4f" % (s.step, s.holding, s.tip_pos, s.steps_left, s.goal_dist, s.jaw_opening))