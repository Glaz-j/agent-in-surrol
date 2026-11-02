def run(robo):
    s = robo.state()
    u = 0.01 * s.world_scale
    print("start tip=%s goal=%s steps_left=%d" % (s.tip_pos, s.desired_goal, s.steps_left))

    goal = s.desired_goal
    tip = s.tip_pos

    # hover above the goal first (free-space fast), then descend onto it
    hover = [goal[0], goal[1], goal[2] + 2.5 * u]
    m = robo.move_to(hover, gripper=1.0, step_clip=0.8 * u, max_steps=20)
    print("hover reached=%s dist=%.4f steps=%d" % (m.reached, m.final_dist, m.steps_used))
    if m.terminated or m.truncated:
        return

    m = robo.move_to([goal[0], goal[1], goal[2]], gripper=1.0,
                     step_clip=0.4 * u, max_steps=20)
    print("descend reached=%s dist=%.4f steps=%d" % (m.reached, m.final_dist, m.steps_used))
    if m.terminated or m.truncated:
        return

    # if not quite there, one more fine attempt
    s = robo.state()
    if not s.success and s.goal_dist > 1.0 * u and s.steps_left > 3:
        m = robo.move_to([goal[0], goal[1], goal[2]], gripper=1.0,
                         step_clip=0.3 * u, max_steps=int(s.steps_left))
        print("refine reached=%s dist=%.4f steps=%d" % (m.reached, m.final_dist, m.steps_used))

    s = robo.state()
    print("end goal_dist=%.4f success=%s step=%d" % (s.goal_dist, s.success, s.step))
