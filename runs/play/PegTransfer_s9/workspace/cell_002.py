s = robo.state()
u = 0.01 * s.world_scale
g = list(s.grasp_point); yaw = s.object_yaw

# Phase 2: slow vertical descent to grasp point
r2 = robo.move_to(g, 1.0, target_yaw=yaw, step_clip=0.4*u, max_steps=10)
s = robo.state()
print('DESC  reached=%s dist=%.4f yaw_ok=%s yaw_err=%.3f used=%d step=%d left=%d tip=%s'
      % (r2.reached, r2.final_dist, r2.angle_reached, r2.angle_error, r2.steps_used, s.step, s.steps_left,
         tuple(round(v,4) for v in s.tip_pos)))

# Phase 3: close jaws
gr = robo.set_gripper(True, steps=4)
s = robo.state()
print('CLOSE jaw %.3f->%.3f blocked=%s grasp_flag=%s step=%d left=%d'
      % (gr.jaw_opening_start, gr.jaw_opening_final, gr.jaws_blocked, gr.grasp_constraint, s.step, s.steps_left))

# Phase 4: vertical lift to create the grasp constraint
tp = list(s.tip_pos)
high = tp[2] + 3.5*u
r3 = robo.move_to([tp[0], tp[1], high], -1.0, step_clip=0.5*u, max_steps=10)
s = robo.state()
print('LIFT  reached=%s dist=%.4f used=%d holding=%s jaw=%.3f step=%d left=%d'
      % (r3.reached, r3.final_dist, r3.steps_used, s.holding, s.jaw_opening, s.step, s.steps_left))
print('      achieved=%s goal_dist=%.5f' % (tuple(round(v,4) for v in s.achieved_goal), s.goal_dist))

if s.holding and not robo.done:
    # Phase 5: carry to above the goal, correcting for live block position
    dg = list(s.desired_goal); ach = list(s.achieved_goal); tp = list(s.tip_pos)
    tx = tp[0] + (dg[0]-ach[0]); ty = tp[1] + (dg[1]-ach[1])
    r4 = robo.move_to([tx, ty, tp[2]], -1.0, step_clip=0.7*u, max_steps=8)
    s = robo.state()
    print('CARRY reached=%s dist=%.4f used=%d step=%d left=%d achieved=%s'
          % (r4.reached, r4.final_dist, r4.steps_used, s.step, s.steps_left,
             tuple(round(v,4) for v in s.achieved_goal)))

    # one live correction for grip slip
    if not robo.done:
        dg = list(s.desired_goal); ach = list(s.achieved_goal); tp = list(s.tip_pos)
        ex = dg[0]-ach[0]; ey = dg[1]-ach[1]
        if abs(ex) > 0.004 or abs(ey) > 0.004:
            r5 = robo.move_to([tp[0]+ex, tp[1]+ey, tp[2]], -1.0, step_clip=0.7*u, max_steps=5)
            s = robo.state()
            print('CORR  used=%d step=%d left=%d achieved=%s goal_dist=%.5f'
                  % (r5.steps_used, s.step, s.steps_left, tuple(round(v,4) for v in s.achieved_goal), s.goal_dist))
        else:
            print('CORR  skipped, residual (%.4f, %.4f)' % (ex, ey))

    # Phase 6: release at transport height, let the block settle onto the peg
    if not robo.done:
        gr2 = robo.set_gripper(False, steps=6)
        s = robo.state()
        print('REL   jaw->%.3f step=%d left=%d achieved=%s goal_dist=%.5f success=%s'
              % (gr2.jaw_opening_final, s.step, s.steps_left,
                 tuple(round(v,4) for v in s.achieved_goal), s.goal_dist, s.success))
else:
    print('GRASP FAILED: holding=False after lift')
    print('      grasp_point now:', tuple(round(v,4) for v in (s.grasp_point or ())), 'object:', tuple(round(v,4) for v in (s.object_pos or ())))
print('DONE-CHECK robo.done =', robo.done)