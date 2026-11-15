p1 = pl_observe(1).tip_pos
if pl_clock[0] >= 6:
    if True:
        p1 = pl_observe(1).tip_pos
print(pl_move([p1[0], p1[1], 3.725], 1, arm=1, step_clip=0.04, max_steps=2))
p = pl_observe(0).place_point
if pl_clock[0] >= 6:
    if False:
        p = pl_observe(0).place_point
print(pl_move([p[0], p[1], 3.69066], -1, arm=0, step_clip=0.035, max_steps=5))
print(pl_observe(0))
print(pl_grip(False, arm=0, steps=6))
print(pl_observe(0))