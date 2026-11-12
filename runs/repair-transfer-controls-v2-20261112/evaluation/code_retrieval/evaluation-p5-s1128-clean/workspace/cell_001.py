s = robo.state()
u = 0.01 * s.world_scale
g = list(s.grasp_point)
dest = list(s.place_point)
high = g[2] + 3.5 * u
remaining = s.steps_left
stages = [
    ([g[0], g[1], g[2] + 2.5*u], 1, 0.8*u, 12),
    (g, 1, 0.3*u, 12),
    (None, -1, 0.0, 4),
    ([g[0], g[1], high], -1, 0.4*u, 12),
    ([dest[0], dest[1], high], -1, 0.8*u, 10),
    (dest, -1, 0.4*u, 40)
]
if not s.terminated and not s.truncated:
    for target, grip, clip, cap in stages:
        if remaining <= 0:
            break
        if target is None:
            result = robo.set_gripper(True, steps=min(cap, remaining))
        else:
            result = robo.move_to(target, gripper=grip, step_clip=clip,
                                  max_steps=min(cap, remaining))
        remaining = remaining - result.steps_used
        print(result)
        if result.terminated or result.truncated:
            break
