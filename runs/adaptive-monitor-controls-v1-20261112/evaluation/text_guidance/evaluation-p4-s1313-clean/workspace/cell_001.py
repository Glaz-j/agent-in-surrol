s = robo.state()
u = 0.01*s.world_scale
g = list(s.grasp_point)
goal = list(s.place_point)
high = g[2] + 3.5*u
left = s.steps_left
ended = s.terminated or s.truncated
plan = [
    ('hover', [g[0], g[1], g[2]+2.5*u], 1, 0.8*u, 12),
    ('descend', g, 1, 0.3*u, 12),
    ('close', g, -1, 0.4*u, 4),
    ('lift', [g[0], g[1], high], -1, 0.4*u, 12),
    ('transport', [goal[0], goal[1], high], -1, 0.8*u, 8),
    ('goal', goal, -1, 0.4*u, 40)
]
for phase, target, grip, speed, budget in plan:
    if ended or left <= 0:
        break
    if phase == 'close':
        result = robo.set_gripper(True, steps=min(4, left))
    else:
        if phase == 'transport':
            budget = max(8, left-8)
        elif phase == 'goal':
            budget = left
        yaw = s.object_yaw if phase == 'hover' or phase == 'descend' else None
        result = robo.move_to(target, gripper=grip, target_yaw=yaw,
                              step_clip=speed, max_steps=min(40, budget, left))
    left = left - result.steps_used
    ended = result.terminated or result.truncated