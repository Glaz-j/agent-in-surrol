s = robo.state()
print("done", robo.done, "| step", s.step, "left", s.steps_left, "trunc", s.truncated, "term", s.terminated, "success", s.success)
print("tip", s.tip_pos, "obj", s.object_pos, "goal_dist", s.goal_dist)