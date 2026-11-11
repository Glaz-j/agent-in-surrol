if active() and ready:
    s0 = robo.state(0)
    h = s0.grasp_point
    yaw = s0.object_yaw
    yaw += round((s0.tip_euler[2] - yaw) / math.pi) * math.pi
    result = robo.move_to([h[0], h[1], ceiling], 1, arm=0, target_yaw=yaw, step_clip=u, max_steps=budget(3))
    print('receiver hover', result)
    ready = result.reached and robo.state(1).holding
if active() and ready:
    h = robo.state(0).grasp_point
    result = robo.move_to(list(h), 1, arm=0, step_clip=0.4 * u, max_steps=budget(4))
    print('receiver descent', result)
    ready = result.final_dist <= 0.1 * u and robo.state(1).holding