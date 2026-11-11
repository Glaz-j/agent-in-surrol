if can_deliver and (not s.terminated) and (not s.truncated):
    destination = list(s.place_point)
    carry = robo.move_to([destination[0], destination[1], transport_z], gripper=-1, step_clip=0.8 * u, max_steps=min(12, max(1, s.steps_left - 6)))
    print('Carry:', carry)
    can_deliver = carry.reached