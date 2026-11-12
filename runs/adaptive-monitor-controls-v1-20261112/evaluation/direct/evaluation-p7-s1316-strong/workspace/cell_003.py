if not (r.terminated or r.truncated):
    r = robo.set_gripper(False, arm=0, steps=2)
if not (r.terminated or r.truncated):
    donor = robo.state(arm=0)
    retreat = list(donor.tip_pos)
    retreat[0] -= 2*u
    r = robo.move_to(retreat, gripper=1, arm=0, step_clip=0.5*u, max_steps=6)