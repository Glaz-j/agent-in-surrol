before = robo.state()
print(before)
if not before.terminated and before.mode == 'roll':
    probe = robo.roll_by(6.0, max_steps=6)
    print(probe)
