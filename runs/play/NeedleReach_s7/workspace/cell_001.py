s = robo.state()
print("task:", robo.task, "n_arms:", robo.n_arms, "world_scale:", robo.world_scale)
print("step:", s.step, "steps_left:", s.steps_left)
print("tip:", s.tip_pos, "euler:", s.tip_euler)
print("grasp_point:", s.grasp_point, "object_pos:", s.object_pos)
print("achieved:", s.achieved_goal, "desired:", s.desired_goal, "goal_dist:", s.goal_dist)
print("place_point:", s.place_point, "holding:", s.holding)

u = 0.01 * s.world_scale
g = s.desired_goal
m = robo.move_to([g[0], g[1], g[2]], gripper=1.0,
                 step_clip=0.01 * s.world_scale, max_steps=20)
print("move:", m.reached, "dist:", m.final_dist, "steps:", m.steps_used)
s2 = robo.state()
print("after tip:", s2.tip_pos, "goal_dist:", s2.goal_dist, "success:", s2.success, "terminated:", s2.terminated, "steps_left:", s2.steps_left)