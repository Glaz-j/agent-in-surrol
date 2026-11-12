if not (r.terminated or r.truncated):
    donor = robo.state(arm=1)
    retreat = [donor.tip_pos[0], donor.tip_pos[1], donor.tip_pos[2]+u]
    r = robo.move_to(retreat, gripper=1, arm=1, step_clip=u, max_steps=2)
if not (r.terminated or r.truncated):
    placing = robo.state(arm=0)
    dest = placing.place_point
    r = robo.move_to([dest[0], dest[1], placing.tip_pos[2]], gripper=-1, arm=0, step_clip=0.7*u, max_steps=7)