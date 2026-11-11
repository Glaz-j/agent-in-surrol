if s.holding and (not s.terminated) and (not s.truncated) and (s.steps_left > 5):
    p = s.place_point
    carry = robo.move_to([p[0], p[1], high], gripper=-1.0, step_clip=u, tol=0.04 * u, max_steps=s.steps_left - 5)
    print('Carry:', carry)
    arrived = carry.reached