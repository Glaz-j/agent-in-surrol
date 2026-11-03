s = robo.state()
u = 0.01 * s.world_scale
g = list(s.grasp_point); p = list(s.place_point); dg = list(s.desired_goal)
high = g[2] + 3.5*u

m = robo.move_to([p[0], p[1], high], -1.0, step_clip=0.8*u)
print("transport:", m)
s = robo.state()
print("after transport: tip", s.tip_pos, "obj", s.object_pos, "holding", s.holding, "goal_dist", round(s.goal_dist, 5), "left", s.steps_left)

# live rigid offset object(base) - tip; correct so base lands on desired_goal x/y
off = (s.object_pos[0] - s.tip_pos[0], s.object_pos[1] - s.tip_pos[1])
tx, ty = dg[0] - off[0], dg[1] - off[1]
d = math.hypot(tx - s.tip_pos[0], ty - s.tip_pos[1])
print("live offset", tuple(round(v,5) for v in off), "-> corrected tip xy", (round(tx,5), round(ty,5)), "corr dist", round(d,5))
if d > 0.0015 and s.holding:
    mc = robo.move_to([tx, ty, high], -1.0, step_clip=0.4*u)
    print("correction:", mc)
    s = robo.state()
    print("after correction: tip", s.tip_pos, "obj", s.object_pos, "goal_dist", round(s.goal_dist, 5))

gr = robo.set_gripper(False, steps=6)
print("release:", gr)
s = robo.state()
print("FINAL: success", s.success, "term", s.terminated, "goal_dist", round(s.goal_dist, 5), "obj", s.object_pos, "achieved", s.achieved_goal, "desired", s.desired_goal, "left", s.steps_left)