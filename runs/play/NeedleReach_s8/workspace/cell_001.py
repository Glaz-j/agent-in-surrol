s = robo.state()
print("state:", s)
print("grasp_point:", s.grasp_point, "desired:", s.desired_goal, "goal_dist:", s.goal_dist)
u = 0.01 * robo.world_scale
mv = robo.move_to(list(s.desired_goal), gripper=1.0, step_clip=1.0*u, max_steps=25)
print("move:", mv)
s2 = robo.state()
print("after: goal_dist=", s2.goal_dist, "success=", s2.success, "terminated=", s2.terminated, "steps_left=", s2.steps_left)