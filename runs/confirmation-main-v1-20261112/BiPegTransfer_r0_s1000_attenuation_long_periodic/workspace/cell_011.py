s0 = robo.state(0)
s1 = robo.state(1)
if s1.holding and (not s0.terminated) and (not s0.truncated):
    g0 = np.array(s0.grasp_point)
    yaw = s0.tip_euler[2] + ((s0.object_yaw - s0.tip_euler[2] + math.pi / 2) % math.pi - math.pi / 2)
    print(robo.move_to([g0[0], g0[1], ceiling], 1, arm=0, target_yaw=yaw, step_clip=u, max_steps=min(3, s0.steps_left)))
    s0 = robo.state(0)
    if not s0.terminated and (not s0.truncated):
        print(robo.move_to(s0.grasp_point, 1, arm=0, step_clip=0.5 * u, max_steps=min(4, s0.steps_left)))