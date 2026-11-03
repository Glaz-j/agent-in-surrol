g = robo.state().desired_goal
r1 = robo.move_to([g[0], g[1], g[2] + 2.5*u], gripper=1.0, step_clip=0.8*u)
print("hover:", r1.reached, "dist=%.4f" % r1.final_dist, "steps=", r1.steps_used, "term=", r1.terminated)
if not robo.done:
    r2 = robo.move_to([g[0], g[1], g[2]], gripper=1.0, step_clip=0.4*u)
    print("descend:", r2.reached, "dist=%.4f" % r2.final_dist, "steps=", r2.steps_used, "term=", r2.terminated)
st = robo.state()
print(st)
print("done:", robo.done)