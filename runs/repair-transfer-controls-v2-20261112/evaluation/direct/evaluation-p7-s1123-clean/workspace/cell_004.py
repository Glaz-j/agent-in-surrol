if not (r.terminated or r.truncated):
    placing = robo.state(arm=1)
    r = robo.move_to(list(placing.place_point), gripper=-1, arm=1, step_clip=0.5*u, max_steps=12)