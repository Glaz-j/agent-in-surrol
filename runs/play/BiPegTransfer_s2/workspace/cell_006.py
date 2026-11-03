s0 = robo.state(0)
off = np.array(s0.tip_pos) - np.array(s0.object_pos)
tgt = np.array(s0.desired_goal) + off
print("off", np.round(off,4), "tgt", np.round(tgt,4), "left", s0.steps_left, "done", robo.done)
if not robo.done and s0.steps_left > 0:
    m = robo.move_to([float(v) for v in tgt], -1.0, arm=0, step_clip=0.05, max_steps=3)
    rep("final carry", m, 0)
print("END done", robo.done, "term", robo.state(0).terminated, "trunc", robo.state(0).truncated,
      "obj", tuple(round(v,3) for v in robo.state(0).object_pos),
      "goal_dist", round(robo.state(0).goal_dist,4), "holding", robo.state(0).holding,
      "step", robo.state(0).step, "left", robo.state(0).steps_left)