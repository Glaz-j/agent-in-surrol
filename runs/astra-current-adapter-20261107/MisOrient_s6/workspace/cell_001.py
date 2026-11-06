before = robo.state()
probe = robo.roll_by(6.0, max_steps=5)
print(probe)
if not robo.done:
    after = robo.state()
    slope = math.degrees(after.misorientation - before.misorientation) / (after.roll_deg - before.roll_deg)
    target = after.roll_deg - math.degrees(after.misorientation) / slope
    print('Measured slope:', slope, 'Target roll:', target)
    result = robo.roll_to(target, max_steps=min(30, after.steps_left))
    print(result)
print(robo.state())