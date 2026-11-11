handoff_ready = False
if active() and robo.state(arm=1).holding:
    receiver = robo.state(arm=0)
    handoff = np.array(receiver.grasp_point)
    approach = move_phase([handoff[0], handoff[1], ceiling], 1, 0, u, 3, receiver.object_yaw + math.pi)
    if approach is not None and approach.reached and active():
        handoff = np.array(robo.state(arm=0).grasp_point)
        descent = move_phase(handoff, 1, 0, 0.52 * u, 4)
        if descent is not None:
            handoff_ready = descent.reached or descent.final_dist < 0.04 * u
print('Receiving approach', robo.state(arm=0))