s = robo.state()
u = 0.01 * s.world_scale
print("task:", robo.task, "| n_arms:", robo.n_arms, "| done:", robo.done)
print("world_scale:", s.world_scale, "| u:", u, "| steps_left:", s.steps_left)
print("tip_pos:", s.tip_pos)
print("tip_euler:", s.tip_euler)
print("jaw_opening:", s.jaw_opening)
print("object_pos:", s.object_pos, "| object_yaw:", s.object_yaw)
print("grasp_point:", s.grasp_point)
print("achieved_goal:", s.achieved_goal)
print("desired_goal:", s.desired_goal, "| place_point:", s.place_point)
print("goal_dist:", s.goal_dist, "| holding:", s.holding, "| success:", s.success)

g = s.grasp_point
p = s.place_point
hover = [g[0], g[1], g[2] + 2.5*u]
lift = [g[0], g[1], g[2] + 3.5*u]
print("planned hover:", hover)
print("planned lift:", lift)
print("dist tip->hover:", sum((a-b)**2 for a,b in zip(hover, s.tip_pos))**0.5)
print("dist hover->grasp:", 2.5*u, "| dist grasp->lift:", 3.5*u)
print("place equals desired:", p == s.desired_goal)
print("yaw target:", s.object_yaw, "current yaw:", s.tip_euler[2])