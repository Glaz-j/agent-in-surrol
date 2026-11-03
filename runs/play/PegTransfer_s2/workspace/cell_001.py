s = robo.state()
u = 0.01 * s.world_scale
g = s.grasp_point
print("task", robo.task, "| n_arms", s.n_arms, "| world_scale", s.world_scale, "| u", u)
print("step", s.step, "| steps_left", s.steps_left, "| done", robo.done)
print("tip", s.tip_pos, "| euler", s.tip_euler, "| jaw", s.jaw_opening)
print("object", s.object_pos, "| object_yaw", s.object_yaw)
print("grasp", s.grasp_point, "| achieved", s.achieved_goal)
print("desired", s.desired_goal, "| place", s.place_point, "| goal_dist", s.goal_dist)
print("holding", s.holding, "| success", s.success, "| truncated", s.truncated)
if g is not None:
    print("hover", [round(g[0],4), round(g[1],4), round(g[2]+2.5*u,4)], "| high", round(g[2]+3.5*u,4))
    print("yaw_t", round(s.object_yaw + math.pi, 4))
    print("fixture_goal", abs(s.place_point[0]-s.desired_goal[0])>1e-6 or abs(s.place_point[1]-s.desired_goal[1])>1e-6)