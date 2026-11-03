des = np.array(robo.state(1).desired_goal)
for i in range(3):
    s = robo.state(1)
    ach = np.array(s.achieved_goal); tip = np.array(s.tip_pos)
    d = des - ach
    err = float(np.linalg.norm(d))
    print("iter", i, "err", round(err,5), "ach", ach, "tip", tip, "steps_left", s.steps_left, "done", robo.done)
    if err < 0.004 or s.steps_left <= 3 or robo.done:
        break
    r = robo.move_to(list(tip + d), -1.0, arm=1, step_clip=0.03, max_steps=8)
    print("   move:", r)
    if robo.done:
        break
s = robo.state(1)
print("FINAL achieved", s.achieved_goal, "desired", s.desired_goal, "goal_dist", round(s.goal_dist,5),
      "holding1", s.holding, "steps_left", s.steps_left, "success", s.success, "done", robo.done)