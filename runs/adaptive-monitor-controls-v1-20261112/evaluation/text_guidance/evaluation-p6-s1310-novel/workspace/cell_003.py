if budget[1] and budget[0] > 4:
    target = [p[0], p[1], high]
    distance = math.sqrt(sum([(target[i] - lift.final_xyz[i])**2 for i in range(3)]))
    allowance = max(10, int(math.ceil(distance / (0.8*u))) + 2)
    move(target, -1, 0.8*u, min(40, budget[0] - 4, allowance))
    jaws(False, 6)