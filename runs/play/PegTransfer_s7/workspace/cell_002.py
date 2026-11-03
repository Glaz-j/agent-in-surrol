s = robo.state(0)
print("pre-transport step=%d holding=%s tip=%s steps_left=%d obj=%s" % (s.step, s.holding, s.tip_pos, s.steps_left, s.object_pos))
place = np.array(s.place_point, dtype=float)
high = s.tip_pos[2]
m4 = robo.move_to([place[0], place[1], high], gripper=-1.0, step_clip=0.7*u, max_steps=15)
print("M4", m4)
s = robo.state(0)
print("after M4 step=%d holding=%s tip=%s obj=%s goal_dist=%.4f" % (s.step, s.holding, s.tip_pos, s.object_pos, s.goal_dist))

rel = robo.set_gripper(False, steps=6)
print("REL", rel)
s = robo.state(0)
print("after REL step=%d holding=%s tip=%s obj=%s achieved=%s goal_dist=%.4f success=%s terminated=%s steps_left=%d" % (s.step, s.holding, s.tip_pos, s.object_pos, s.achieved_goal, s.goal_dist, s.success, s.terminated, s.steps_left))
print("DONE?", robo.done)