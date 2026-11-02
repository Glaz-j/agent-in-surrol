def run(robo):
    s = robo.state()
    u = 0.01 * s.world_scale
    print("start tip=%s goal=%s steps_left=%s" % (s.tip_pos, s.desired_goal, s.steps_left))

    goal = list(s.desired_goal)

    # If a grasp point exists the object would need picking, but NeedleReach
    # is pure reaching onto desired_goal.
    # Hover above the goal, then descend onto it.
    hover = [goal[0], goal[1], goal[2] + 2.5 * u]
    robo.move_to(hover, gripper=1.0, step_clip=0.8 * u)
    m = robo.move_to(goal, gripper=1.0, step_clip=0.3 * u)
    print("final dist=%.4f reached=%s goal_dist=%.4f" % (m.final_dist, m.reached, robo.state().goal_dist))

    # If we did not get close enough, try a bit harder directly.
    if not robo.done and robo.state().goal_dist > 0.01 * u:
        robo.move_to(goal, gripper=1.0, step_clip=0.3 * u)
        print("retry goal_dist=%.4f" % robo.state().goal_dist)
    return
