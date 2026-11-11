s = robo.state()
if not s.terminated and not s.truncated and s.holding:
    target = [s.place_point[0], s.place_point[1], s.tip_pos[2]]
    print('Carry over target peg:', robo.move_to(target, gripper=-1, step_clip=0.01*s.world_scale, max_steps=11))
    s = robo.state()
    if not s.terminated and not s.truncated:
        print('Release and settle:', robo.set_gripper(False, steps=min(6, s.steps_left)))
print('Final state:', robo.state())