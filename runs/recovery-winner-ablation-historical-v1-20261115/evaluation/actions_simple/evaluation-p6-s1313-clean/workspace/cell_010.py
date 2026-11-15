if not robo.done:
    print('Release onto peg', pl_grip(False, steps=6))
print(pl_observe())
ev_snapshot(4)