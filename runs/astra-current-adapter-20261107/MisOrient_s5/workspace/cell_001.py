before = robo.state()
print(before)
if before.mode == 'roll' and not robo.done:
    probe = robo.roll_by(6.0, max_steps=min(6, before.steps_left))
    print(probe)
