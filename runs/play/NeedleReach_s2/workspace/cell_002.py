s = robo.state()
u = 0.01 * s.world_scale          # 0.05 world units
goal = list(s.desired_goal)
hover = [goal[0], goal[1], goal[2] + 2.5 * u]
print("u:", u, "goal:", goal, "hover:", hover)
try:
    m1 = robo.move_to(hover, gripper=1.0, step_clip=1.0 * u, tol=0.002)
    print("hover:", m1.reached, m1.final_dist, m1.steps_used, "terminated:", m1.terminated)
    if not robo.done:
        m2 = robo.move_to(goal, gripper=1.0, step_clip=0.4 * u, tol=0.001)
        print("descend:", m2.reached, m2.final_dist, m2.steps_used, "terminated:", m2.terminated)
except BaseException as e:
    print("EPISODE:", type(e).__name__, e)
print("done:", robo.done)
print("state:", robo.state())