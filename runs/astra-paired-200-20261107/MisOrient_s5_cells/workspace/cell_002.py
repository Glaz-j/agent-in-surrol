slope = math.degrees(after.misorientation - before.misorientation) / (after.roll_deg - before.roll_deg)
target = after.roll_deg - math.degrees(after.misorientation) / slope
print('slope:', slope, 'target_deg:', target)
print(robo.roll_to(target, max_steps=30))
print(robo.state())