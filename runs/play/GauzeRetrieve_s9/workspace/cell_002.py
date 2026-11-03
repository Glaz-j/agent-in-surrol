try:
    s = robo.state()
    u = 0.01 * s.world_scale
    print('pre step=%d left=%d holding=%s tip=%s ach=%s dist=%.5f' % (s.step, s.steps_left, s.holding, s.tip_pos, s.achieved_goal, s.goal_dist))
    if s.holding:
        off = [s.achieved_goal[i] - s.tip_pos[i] for i in range(3)]
        tgt = [s.desired_goal[i] - off[i] for i in range(3)]
        print('offset=', [round(v,5) for v in off], 'target=', [round(v,5) for v in tgt])
        m = robo.move_to(tgt, -1.0, step_clip=0.4*u, max_steps=15)
        print('GOTO reached=%s dist=%.5f steps=%d terminated=%s' % (m.reached, m.final_dist, m.steps_used, m.terminated))
        s = robo.state()
        print('after step=%d left=%d tip=%s ach=%s dist=%.5f holding=%s terminated=%s' % (s.step, s.steps_left, s.tip_pos, s.achieved_goal, s.goal_dist, s.holding, s.terminated))
        if not s.terminated and s.goal_dist > 0.002:
            off = [s.achieved_goal[i] - s.tip_pos[i] for i in range(3)]
            tgt = [s.desired_goal[i] - off[i] for i in range(3)]
            m2 = robo.move_to(tgt, -1.0, step_clip=0.3*u, max_steps=8)
            print('CORR reached=%s dist=%.5f steps=%d terminated=%s' % (m2.reached, m2.final_dist, m2.steps_used, m2.terminated))
            s = robo.state()
            print('final step=%d left=%d dist=%.5f terminated=%s' % (s.step, s.steps_left, s.goal_dist, s.terminated))
    else:
        print('NOT HOLDING - abort')
except BaseException as e:
    print('EPISODE END:', type(e).__name__, e)
    try:
        s = robo.state()
        print('state after end: step=%d dist=%.5f terminated=%s success=%s' % (s.step, s.goal_dist, s.terminated, s.success))
    except BaseException:
        pass