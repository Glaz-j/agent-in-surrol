s = robo.state()
print(s)
u = 0.01 * s.world_scale
g = np.array(s.grasp_point, dtype=float)
high = min(g[2] + 3.0 * u, 0.745 * s.world_scale)
yaw = s.object_yaw
if abs(math.atan2(math.sin(yaw - s.tip_euler[2]), math.cos(yaw - s.tip_euler[2]))) > math.pi / 2:
    yaw += math.pi
ready = False
if not s.terminated and (not s.truncated):
    hover = g.copy()
    hover[2] += 0.6 * u
    r = robo.move_to(hover.tolist(), gripper=1, target_yaw=yaw, step_clip=u, max_steps=7)
    print('Approach', r)
    if r.reached:
        r = robo.move_to(g.tolist(), gripper=1, step_clip=0.4 * u, max_steps=4)
        print('Final descent', r)
        ready = r.reached