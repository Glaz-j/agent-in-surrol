if not (r.terminated or r.truncated):
    receiver = robo.state(arm=0)
    handoff = list(receiver.grasp_point)
    hover = [handoff[0], handoff[1], handoff[2]+0.5*u]
    r = robo.move_to(hover, gripper=1, arm=0, target_yaw=receiver.object_yaw+math.pi, step_clip=u, max_steps=3)
if not (r.terminated or r.truncated):
    r = robo.move_to(handoff, gripper=1, arm=0, step_clip=0.4*u, max_steps=3)
if not (r.terminated or r.truncated):
    r = robo.set_gripper(True, arm=0, steps=3)
if not (r.terminated or r.truncated):
    r = robo.set_gripper(False, arm=1, steps=2)