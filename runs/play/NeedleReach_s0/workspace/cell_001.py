s = robo.state()
u = 0.01 * s.world_scale
gx, gy, gz = s.desired_goal
print('start tip', s.tip_pos, 'euler', s.tip_euler)
print('goal', (gx, gy, gz), 'achieved', s.achieved_goal, 'goal_dist', s.goal_dist)
print('steps_left', s.steps_left, 'u', u, 'holding', s.holding)

# Reach task: achieved_goal tracks the tool tip itself.
# Phase 1: hover 2.5u above the goal at full speed.
hover = [gx, gy, gz + 2.5 * u]
m1 = robo.move_to(hover, gripper=1.0, step_clip=1.0 * u, tol=0.001, max_steps=15)
print('hover: reached=%s dist=%.5f steps=%d term=%s' % (m1.reached, m1.final_dist, m1.steps_used, m1.terminated))

if not robo.done:
    # Phase 2: slow vertical descent onto the goal.
    m2 = robo.move_to([gx, gy, gz], gripper=1.0, step_clip=0.5 * u, tol=0.0008, max_steps=15)
    print('descend: reached=%s dist=%.5f steps=%d term=%s' % (m2.reached, m2.final_dist, m2.steps_used, m2.terminated))
    print('final tip', robo.state().tip_pos, 'goal_dist', robo.state().goal_dist)

st = robo.state()
print('done', robo.done, 'steps_left', st.steps_left, 'goal_dist', st.goal_dist, 'success', st.success)