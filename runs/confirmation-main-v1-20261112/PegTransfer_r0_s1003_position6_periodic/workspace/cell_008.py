if not s.terminated and (not s.truncated) and s.holding:
    unit = 0.01 * s.world_scale
    place = s.place_point if s.place_point is not None else s.desired_goal
    target = [place[0], place[1], s.tip_pos[2]]
    carry = robo.move_to(target, gripper=-1, step_clip=0.8 * unit, max_steps=min(14, s.steps_left))
    print(carry)
    transport_ok = carry.reached
else:
    print('Transport skipped: no active grasp or episode already ended.')