s = robo.state()
u = 0.01 * s.world_scale
print("task:", robo.task, "| n_arms:", robo.n_arms, "| step:", s.step, "| steps_left:", s.steps_left)
print("tip:", s.tip_pos, "| euler:", s.tip_euler)
print("desired_goal:", s.desired_goal, "| achieved:", s.achieved_goal, "| goal_dist:", s.goal_dist)
print("grasp_point:", s.grasp_point, "| holding:", s.holding, "| jaw:", s.jaw_opening)
print("u =", u)

m = robo.move_to(list(s.desired_goal), gripper=1.0, step_clip=0.8 * u, max_steps=40)
print("move:", m.reached, "final_dist:", round(m.final_dist, 5), "steps_used:", m.steps_used,
      "terminated:", m.terminated, "truncated:", m.truncated)

s2 = robo.state()
print("after tip:", s2.tip_pos, "| goal_dist:", round(s2.goal_dist, 5),
      "| success:", s2.success, "| terminated:", s2.terminated, "| steps_left:", s2.steps_left)