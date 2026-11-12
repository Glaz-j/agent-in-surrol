if budget[1]:
    donor = robo.state(arm=1)
    move([donor.tip_pos[0], donor.tip_pos[1], safe_z], 1, 1, u, 2)
if budget[1] and budget[0] > 4:
    receiver = robo.state(arm=0)
    dest = receiver.place_point
    target = [dest[0], dest[1], receiver.tip_pos[2]]
    distance = math.sqrt(sum([(target[i] - receiver.tip_pos[i])**2 for i in range(3)]))
    allowance = max(7, int(math.ceil(distance / (0.7*u))) + 2)
    move(target, -1, 0, 0.7*u, min(40, budget[0] - 4, allowance))
    jaws(False, 0, 6)