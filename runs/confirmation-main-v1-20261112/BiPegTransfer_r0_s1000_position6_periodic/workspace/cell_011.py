s0 = robo.state(arm=0)
s1 = robo.state(arm=1)
receiver_ready = False
if s1.holding and (not s0.terminated) and (not s0.truncated):
    handoff = np.array(s0.grasp_point)
    if np.linalg.norm(np.array(s0.tip_pos[:2]) - handoff[:2]) < 0.04 * u:
        approach = robo.move_to(handoff.tolist(), 1, arm=0, step_clip=0.4 * u, max_steps=5)
        print('Receiver descent', approach)
        receiver_ready = approach.reached