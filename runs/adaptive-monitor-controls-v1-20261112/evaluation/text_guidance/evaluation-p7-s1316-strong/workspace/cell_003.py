jaws(False, 0, 2)
if budget[1]:
    donor = robo.state(arm=0)
    retreat = list(donor.tip_pos)
    retreat[0] -= 2*u
    move(retreat, 1, 0, 6)
if budget[1]:
    receiver = robo.state(arm=1)
    target = list(receiver.place_point)
    distance = math.sqrt(sum([(target[i] - receiver.tip_pos[i])**2 for i in range(3)]))
    allowance = max(12, int(math.ceil(distance / (0.5*u))) + 2)
    move(target, -1, 1, min(40, budget[0], allowance))