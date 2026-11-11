s = robo.state()
print('Live checkpoint:', s)
u = 0.01 * s.world_scale
g = np.array(s.grasp_point, dtype=float)
place = np.array(s.place_point, dtype=float)
high = float(g[2] + 3.0 * u)
yaw = s.object_yaw + round((s.tip_euler[2] - s.object_yaw) / math.pi) * math.pi
ready = False
if not (s.terminated or s.truncated):
    hover = g.copy()
    hover[2] += 0.8 * u
    result = robo.move_to(hover.tolist(), gripper=1, target_yaw=yaw, step_clip=u, max_steps=7)
    print('Short hover:', result)
    if result.reached and (not robo.done):
        result = robo.move_to(g.tolist(), gripper=1, step_clip=0.5 * u, max_steps=4)
        print('Final descent:', result)
        ready = result.reached