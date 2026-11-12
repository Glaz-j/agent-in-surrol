if not (r.terminated or r.truncated):
    receiving = robo.state(arm=1)
    g1 = list(receiving.grasp_point)
    hover = [g1[0], g1[1], g1[2]+0.16*u]
    r = robo.move_to(hover, gripper=1, arm=1, target_pitch=pitch, step_clip=0.5*u, max_steps=3)
if not (r.terminated or r.truncated):
    r = robo.move_to(g1, gripper=1, arm=1, target_pitch=pitch, step_clip=0.5*u, max_steps=3)
if not (r.terminated or r.truncated):
    r = robo.set_gripper(True, arm=1, steps=4)