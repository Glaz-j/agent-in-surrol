s0 = robo.state(0)
s1 = robo.state(1)
if ready and (not s0.terminated) and (not s0.truncated):
    print(robo.move_to([s1.tip_pos[0], s1.tip_pos[1], ceiling], 1, arm=1, step_clip=u, max_steps=min(2, s0.steps_left)))
print(robo.state(0))