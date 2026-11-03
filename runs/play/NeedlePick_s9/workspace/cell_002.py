g = list(robo.state().grasp_point)
u = 0.01 * robo.state().world_scale
hover = [g[0], g[1], g[2] + 2.5*u]
m1 = robo.move_to(hover, 1.0, step_clip=0.8*u)
print("hover:", m1)
m2 = robo.move_to(g, 1.0, step_clip=0.3*u)
print("descend:", m2)
gr = robo.set_gripper(True, steps=4)
print("close:", gr)
lift = [g[0], g[1], g[2] + 3.5*u]
m3 = robo.move_to(lift, -1.0, step_clip=0.4*u)
print("lift:", m3)
s2 = robo.state()
print("AFTER LIFT: holding=", s2.holding, "step=", s2.step, "steps_left=", s2.steps_left,
      "jaw=", s2.jaw_opening, "achieved=", s2.achieved_goal, "goal_dist=", s2.goal_dist,
      "terminated=", s2.terminated)