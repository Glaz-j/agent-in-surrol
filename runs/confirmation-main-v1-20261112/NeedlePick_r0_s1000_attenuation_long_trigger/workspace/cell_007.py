s = robo.state()
print('Retry checkpoint:', s)
u = 0.01 * s.world_scale
if not s.terminated and (not s.truncated) and (not s.holding):
    g = np.array(s.grasp_point)
    approach = g + np.array([0.0, 0.0, 0.4 * u])
    print('Open approach:', robo.move_to(approach.tolist(), gripper=1, target_yaw=s.object_yaw, step_clip=u, max_steps=min(5, s.steps_left)))