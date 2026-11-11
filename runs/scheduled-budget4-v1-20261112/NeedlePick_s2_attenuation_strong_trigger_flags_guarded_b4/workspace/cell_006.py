if not (s.terminated or s.truncated):
    print('Lift:', robo.move_to([pregrasp[0], pregrasp[1], carry_z], gripper=-1, max_steps=min(12, s.steps_left)))