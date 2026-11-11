if running() and robo.state(1).holding:
    q = robo.state(0)
    hover = np.array(q.grasp_point)
    hover[2] = ceiling_z
    yaw = q.tip_euler[2] + (q.object_yaw - q.tip_euler[2] + math.pi / 2) % math.pi - math.pi / 2
    print('Correct hover', robo.move_to(hover, 1, arm=0, target_yaw=yaw, step_clip=unit, max_steps=min(3, q.steps_left)))
    if running():
        q = robo.state(0)
        print('Vertical approach', robo.move_to(q.grasp_point, 1, arm=0, step_clip=0.5 * unit, max_steps=min(4, q.steps_left)))