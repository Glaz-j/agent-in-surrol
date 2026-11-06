g = s.desired_goal
# Empty-tool transit above the target, then a vertical final approach.
print(robo.move_to([g[0], g[1], g[2]+0.075], gripper=1, step_clip=0.05, max_steps=15))
if not robo.done:
    print(robo.move_to(g, gripper=1, step_clip=0.02, max_steps=10))
print(robo.state())