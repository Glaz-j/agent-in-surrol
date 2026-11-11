s = robo.state(0)
r = robo.state(1)
if r.holding and (not s.terminated) and (not s.truncated):
    h = np.array(s.grasp_point)
    print(robo.move_to(h, 1, arm=0, step_clip=0.5 * u, max_steps=min(4, s.steps_left)))
s = robo.state(0)