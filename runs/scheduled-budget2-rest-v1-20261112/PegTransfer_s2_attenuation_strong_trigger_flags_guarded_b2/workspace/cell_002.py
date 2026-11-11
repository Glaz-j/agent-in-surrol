s = robo.state()
print('Live state:', s)
u = 0.01 * s.world_scale
g = np.array(s.grasp_point, dtype=float)
high = float(g[2] + 3.5 * u)
yaw = s.object_yaw + math.pi
ready = False
if not (s.terminated or s.truncated):
    hover = [float(g[0]), float(g[1]), float(g[2] + 0.9 * u)]
    r = robo.move_to(hover, gripper=1, target_yaw=yaw, step_clip=u, max_steps=7)
    print('Approach:', r)
    if r.reached and (not (robo.state().terminated or robo.state().truncated)):
        r = robo.move_to(g.tolist(), gripper=1, step_clip=0.4 * u, max_steps=5)
        print('Final vertical descent:', r)
        ready = r.reached