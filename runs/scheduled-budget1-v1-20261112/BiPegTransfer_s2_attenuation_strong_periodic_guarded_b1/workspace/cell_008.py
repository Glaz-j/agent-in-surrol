def nearest_yaw(s):
    a = s.object_yaw
    return min([a - math.pi, a, a + math.pi], key=lambda x: abs(math.atan2(math.sin(x - s.tip_euler[2]), math.cos(x - s.tip_euler[2]))))