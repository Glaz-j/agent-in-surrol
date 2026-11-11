s = robo.state()
print('Live checkpoint:', s)
u = 0.01 * s.world_scale
if not s.terminated and (not s.truncated) and (not s.holding):
    g = np.array(s.grasp_point, dtype=float)
    yaw = s.object_yaw + math.pi
    print('Alternate approach:', robo.move_to(g.tolist(), gripper=1, target_yaw=yaw, step_clip=u, max_steps=min(6, s.steps_left)))