if running() and right.holding:
    donor_target = np.array(right.tip_pos)
    donor_target[1] = -0.5 * unit
    shift = donor_target - np.array(right.tip_pos)
    receiver_hover = np.array(left.grasp_point) + shift
    receiver_hover[2] = ceiling_z
    receiver_yaw = left.tip_euler[2] + (left.object_yaw - left.tip_euler[2] + math.pi / 2) % math.pi - math.pi / 2
    print('Carry and align', robo.move_to_both(receiver_hover, 1, donor_target, -1, target_angle0=receiver_yaw, step_clip=0.7 * unit, max_steps=min(8, left.steps_left)))