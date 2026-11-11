if s.holding and (not s.terminated) and (not s.truncated):
    target = np.array(s.tip_pos)
    target[:2] += np.array(s.desired_goal)[:2] - np.array(s.achieved_goal)[:2]
    print(robo.move_to(target, -1, arm=0, step_clip=0.7 * u, max_steps=min(6, s.steps_left)))