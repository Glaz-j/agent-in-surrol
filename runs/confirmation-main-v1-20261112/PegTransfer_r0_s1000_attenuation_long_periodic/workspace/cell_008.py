if not s.terminated and (not s.truncated) and s.holding and (s.steps_left > 4):
    destination = s.place_point
    transport_height = s.tip_pos[2]
    delivery = robo.move_to([destination[0], destination[1], transport_height], gripper=-1, step_clip=0.01 * s.world_scale, tol=0.0015, max_steps=s.steps_left - 4)
    print('Transport:', delivery)
    s = robo.state()
    if not s.terminated and (not s.truncated) and (delivery.final_dist < 0.01):
        print('Release above peg:', robo.set_gripper(False, steps=min(6, s.steps_left)))