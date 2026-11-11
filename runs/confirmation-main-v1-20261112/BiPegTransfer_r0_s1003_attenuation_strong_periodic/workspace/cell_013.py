if active() and robo.state(1).holding:
    a = robo.state(0)
    yaw = a.tip_euler[2] + (a.object_yaw - a.tip_euler[2] + math.pi / 2) % math.pi - math.pi / 2
    hover = [a.grasp_point[0], a.grasp_point[1], ceiling]
    print('Recipient hover', robo.move_to(hover, 1, arm=0, target_yaw=yaw, step_clip=u, tol=0.003, max_steps=min(3, a.steps_left)))