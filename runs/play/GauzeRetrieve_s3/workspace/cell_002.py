s = robo.state()
u = 0.01 * s.world_scale
g = list(s.grasp_point)
yaw = s.object_yaw
grasp = [g[0], g[1], g[2]]
hover = [g[0], g[1], g[2] + 2.5*u]
lift  = [g[0], g[1], g[2] + 3.5*u]

mv = {}
mv['hover'] = robo.move_to(hover, 1.0, target_yaw=yaw, step_clip=0.8*u)
print("hover:", mv['hover'])
print("  step now:", robo.state().step, "steps_left:", robo.state().steps_left)

mv['descend'] = robo.move_to(grasp, 1.0, target_yaw=yaw, step_clip=0.3*u)
print("descend:", mv['descend'])
print("  step now:", robo.state().step)

grip = robo.set_gripper(True, steps=4)
print("close:", grip)
print("  step now:", robo.state().step)

mv['lift'] = robo.move_to(lift, -1.0)
print("lift:", mv['lift'])
s2 = robo.state()
print("AFTER LIFT -> step:", s2.step, "holding:", s2.holding,
      "jaw_opening:", s2.jaw_opening, "goal_dist:", s2.goal_dist,
      "achieved:", s2.achieved_goal, "tip:", s2.tip_pos)