s = robo.state()
u = 0.01 * s.world_scale
g = list(s.grasp_point)
goal = list(s.place_point)
high = g[2] + 3.5 * u
remaining = s.steps_left
stages = [
    ([g[0], g[1], g[2] + 2.5*u], 1, 0.8*u, 12, s.object_yaw),
    (g, 1, 0.3*u, 12, s.object_yaw),
    (None, -1, 0.0, 4, None),
    ([g[0], g[1], high], -1, 0.4*u, 12, None),
    ([goal[0], goal[1], high], -1, 0.8*u, 8, None),
    (list(s.desired_goal), -1, 0.4*u, 40, None)
]
if not s.terminated and not s.truncated:
    for target, grip, clip, cap, yaw in stages:
        if remaining <= 0:
            break
        if target is None:
            result = robo.set_gripper(True, steps=min(cap, remaining))
        else:
            result = robo.move_to(target, gripper=grip, target_yaw=yaw,
                                  step_clip=clip, max_steps=min(cap, remaining))
        remaining = remaining - result.steps_used
        print(result)
        if result.terminated or result.truncated:
            break
