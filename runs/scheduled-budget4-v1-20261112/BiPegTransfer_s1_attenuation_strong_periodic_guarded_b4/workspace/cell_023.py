if running() and robo.state(0).holding:
    receiver = robo.state(0)
    destination = receiver.place_point or receiver.desired_goal
    available = receiver.steps_left - 6
    if available > 0:
        result = robo.move_to([destination[0], destination[1], receiver.tip_pos[2]], gripper=-1, arm=0, step_clip=0.7 * unit, max_steps=min(9, available))
        print(result)
        delivery_ready = result.reached
else:
    print('Receiver attachment not established; no empty transport.')