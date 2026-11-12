s = robo.state()
if not s.terminated and not s.truncated:
    result = robo.move_to(list(s.desired_goal), gripper=1.0, step_clip=0.01*s.world_scale, max_steps=s.steps_left)