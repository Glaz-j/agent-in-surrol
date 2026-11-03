s = robo.state()
u = 0.01 * s.world_scale
print("task", robo.task, "n_arms", robo.n_arms)
print("step", s.step, "steps_left", s.steps_left)
print("tip", s.tip_pos, "yaw", s.tip_euler[2])
print("goal", s.desired_goal, "goal_dist", s.goal_dist)
print("grasp_point", s.grasp_point, "holding", s.holding)

goal = list(s.desired_goal)
hover = [goal[0], goal[1], goal[2] + 2.5 * u]

m1 = robo.move_to(hover, gripper=1.0, step_clip=0.8 * u, max_steps=20)
print("hover reached", m1.reached, "final_dist", m1.final_dist, "steps_used", m1.steps_used)

if not robo.done:
    try:
        m2 = robo.move_to(goal, gripper=1.0, step_clip=0.3 * u, max_steps=25)
        print("descend reached", m2.reached, "final_dist", m2.final_dist, "steps_used", m2.steps_used, "terminated", m2.terminated)
    except BaseException as e:
        print("move raised:", type(e).__name__, e)

s2 = robo.state()
print("FINAL step", s2.step, "tip", s2.tip_pos, "goal", s2.desired_goal)
print("goal_dist", s2.goal_dist, "success", s2.success, "terminated", s2.terminated, "robo.done", robo.done)