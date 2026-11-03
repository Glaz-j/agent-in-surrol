s0 = robo.state(0)
s1 = robo.state(1)
u = 0.01 * s0.world_scale
print("task", robo.task, "n_arms", robo.n_arms, "u", u, "steps_left", s0.steps_left, "ws", s0.world_scale)
for i, s in enumerate((s0, s1)):
    print("--- arm", i)
    print("tip", np.round(s.tip_pos, 4), "euler", np.round(s.tip_euler, 3), "jaw", round(s.jaw_opening, 3))
    print("obj", None if s.object_pos is None else np.round(s.object_pos, 4),
          "obj_yaw", round(s.object_yaw, 4) if s.object_yaw is not None else None)
    print("grasp", None if s.grasp_point is None else np.round(s.grasp_point, 4))
    print("ach", np.round(s.achieved_goal, 4), "des", np.round(s.desired_goal, 4),
          "place", None if s.place_point is None else np.round(s.place_point, 4))
    print("holding", s.holding, "goal_dist", round(s.goal_dist, 4), "step", s.step)