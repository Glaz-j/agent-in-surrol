s0 = robo.state(0)
s1 = robo.state(1)
ready = np.linalg.norm(np.array(s0.tip_pos) - np.array(s0.grasp_point)) < 0.15 * u