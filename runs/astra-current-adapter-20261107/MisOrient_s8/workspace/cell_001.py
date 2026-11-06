before = robo.state()
print(before)
probe = robo.roll_by(6.0, max_steps=5)
print(probe)
if not robo.done:
    after = robo.state()
    slope = math.degrees(after.misorientation-before.misorientation)/(after.roll_deg-before.roll_deg)
    target = after.roll_deg - math.degrees(after.misorientation)/slope
    print('slope:', slope, 'target:', target)
    result = robo.roll_to(target, max_steps=30)
    print(result)
print('done:', robo.done)