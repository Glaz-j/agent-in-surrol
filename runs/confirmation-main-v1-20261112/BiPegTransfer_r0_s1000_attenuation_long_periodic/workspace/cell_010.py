if s1.holding and (not s1.terminated) and (not s1.truncated):
    shift_y = 0.32 * u - s0.grasp_point[1]
    carrier = np.array(s1.tip_pos)
    carrier[1] += shift_y
    receiver = [s0.grasp_point[0], s0.grasp_point[1] + shift_y, ceiling]
    yaw = s0.tip_euler[2] + ((s0.object_yaw - s0.tip_euler[2] + math.pi / 2) % math.pi - math.pi / 2)
    print(robo.move_to_both(receiver, 1, carrier.tolist(), -1, target_angle0=yaw, step_clip=0.7 * u, max_steps=min(6, s1.steps_left)))