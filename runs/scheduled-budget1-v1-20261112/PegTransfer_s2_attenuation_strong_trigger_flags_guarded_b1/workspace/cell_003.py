s = robo.state()
grasp_ready = False
if not s.terminated and (not s.truncated) and (np.linalg.norm(np.array(s.tip_pos)[:2] - g[:2]) < 0.003):
    descent = robo.move_to(g.tolist(), gripper=1, step_clip=0.5 * u, max_steps=6)
    print('Descent:', descent)
    grasp_ready = descent.reached
s = robo.state()