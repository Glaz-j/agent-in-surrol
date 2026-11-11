s = robo.state(0)
r = robo.state(1)
if not s.terminated and (not s.truncated) and (not r.holding):
    print(robo.move_to([r.tip_pos[0], r.tip_pos[1], ceiling], 1, arm=1, step_clip=u, max_steps=min(2, s.steps_left)))
print(robo.state(0))