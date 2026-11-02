def run(robo):
    s = robo.state()
    u = 0.01 * s.world_scale
    tip = s.tip_pos
    goal = s.desired_goal
    print(f"NeedleReach: tip={tip} goal={goal} steps_left={s.steps_left}")

    # Hover above the goal, then descend onto it.
    hover = [goal[0], goal[1], goal[2] + 2.5 * u]
    m1 = robo.move_to(hover, gripper=1.0, step_clip=0.8 * u)
    print(f"hover reached={m1.reached} dist={m1.final_dist:.4f} steps={m1.steps_used}")
    if m1.terminated:
        return

    m2 = robo.move_to([goal[0], goal[1], goal[2]], gripper=1.0, step_clip=0.3 * u)
    print(f"descend reached={m2.reached} dist={m2.final_dist:.4f} steps={m2.steps_used}")
    if m2.terminated:
        return

    # If not quite there, nudge directly to the goal.
    if not m2.reached:
        m3 = robo.move_to([goal[0], goal[1], goal[2]], gripper=1.0, step_clip=0.3 * u)
        print(f"nudge reached={m3.reached} dist={m3.final_dist:.4f}")

    st = robo.state()
    print(f"final: goal_dist={st.goal_dist:.4f} success={st.success} steps_left={st.steps_left}")
