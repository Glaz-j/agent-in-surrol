assert marker == 42
state = robo.state()
move = robo.move_to([0.2, 0.3, 0.4], gripper=1, max_steps=1)
print('PERSIST_OK', marker, repr(state), repr(move))