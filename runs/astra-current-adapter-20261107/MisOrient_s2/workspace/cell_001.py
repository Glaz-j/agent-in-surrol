before = robo.state()
print(before)
if before.mode == 'roll' and not robo.done:
    probe = robo.roll_by(6.0, max_steps=min(10, before.steps_left))
    print(probe)
    if not robo.done:
        after = robo.state()
        slope = math.degrees(after.misorientation-before.misorientation)/(after.roll_deg-before.roll_deg)
        target = after.roll_deg-math.degrees(after.misorientation)/slope
        print(robo.roll_to(target, max_steps=min(30, after.steps_left)))
print('done:', robo.done)