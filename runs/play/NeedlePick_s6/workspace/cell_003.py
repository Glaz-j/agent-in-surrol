s = robo.state()
u = 0.01 * s.world_scale
des = np.array(s.desired_goal)
tgt = des - (np.array(s.achieved_goal) - np.array(s.tip_pos))
print("transport target tip", tuple(round(v, 4) for v in tgt))
try:
    m = robo.move_to(list(tgt), -1.0, step_clip=0.8 * u, max_steps=15)
    print("transport: reached", m.reached, "steps", m.steps_used, "dist", round(m.final_dist, 5), "term", m.terminated)
except BaseException as e:
    print("transport ended:", type(e).__name__, e)
s = robo.state()
print("after transport: step", s.step, "left", s.steps_left, "goal_dist", round(s.goal_dist, 5),
      "done", robo.done, "holding", s.holding,
      "tip", tuple(round(v, 4) for v in s.tip_pos), "achieved", tuple(round(v, 4) for v in s.achieved_goal))

for i in range(2):
    if robo.done or s.terminated:
        print("terminated, stop"); break
    off = np.array(s.achieved_goal) - np.array(s.tip_pos)
    tgt = np.array(s.desired_goal) - off
    d = float(np.linalg.norm(tgt - np.array(s.tip_pos)))
    print("correction", i, "needed", round(d, 5), "goal_dist", round(s.goal_dist, 5))
    if d < 0.0015:
        print("close enough"); break
    try:
        m = robo.move_to(list(tgt), -1.0, step_clip=0.5 * u, max_steps=6)
        print("  move: reached", m.reached, "steps", m.steps_used, "term", m.terminated)
    except BaseException as e:
        print("  corr ended:", type(e).__name__, e)
        break
    s = robo.state()
    print("  now: step", s.step, "left", s.steps_left, "goal_dist", round(s.goal_dist, 5), "done", robo.done)

s = robo.state()
print("FINAL: step", s.step, "left", s.steps_left, "goal_dist", round(s.goal_dist, 5),
      "success", s.success, "holding", s.holding, "jaw", round(s.jaw_opening, 3))