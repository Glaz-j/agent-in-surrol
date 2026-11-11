def aligned_yaw(q):
    return q.tip_euler[2] + ((q.object_yaw - q.tip_euler[2] + math.pi / 2) % math.pi - math.pi / 2)