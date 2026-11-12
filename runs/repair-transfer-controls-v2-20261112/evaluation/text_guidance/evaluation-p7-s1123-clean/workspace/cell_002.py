p0 = list(s0.grasp_point)
p1 = list(s1.grasp_point)
p1[2] += 0.16*u
if budget[1]:
    pair = robo.move_to_both(p0, -1, p1, 1, target_angle0=-math.pi/6, target_angle1=-math.pi/6, step_clip=0.5*u, max_steps=min(15, budget[0]))
    record(pair.first)
if budget[1]:
    receiver = robo.state(arm=1)
    g1 = list(receiver.grasp_point)
    hover = [g1[0], g1[1], g1[2] + 0.16*u]
    move(hover, 1, 1, 3, -math.pi/6)
    move(g1, 1, 1, 3, -math.pi/6)
    jaws(True, 1, 4)