if not s.terminated and (not s.truncated):
    lift = np.array(s.tip_pos)
    lift[2] = max(s.desired_goal[2], s.grasp_point[2] + 3.0 * u)
    print('Vertical lift:', robo.move_to(lift.tolist(), gripper=-1, step_clip=0.7 * u, max_steps=min(6, s.steps_left)))