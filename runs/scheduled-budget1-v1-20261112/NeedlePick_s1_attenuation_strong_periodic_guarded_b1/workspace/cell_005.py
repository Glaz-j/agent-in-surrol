if active():
    print('Lift:', robo.move_to([g[0], g[1], high], gripper=-1, max_steps=min(12, robo.state().steps_left)))
    print('After lift:', robo.state())