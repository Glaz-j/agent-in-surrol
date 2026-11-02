def run(robo):
    import math

    state = robo.state()
    u = 0.01 * state.world_scale
    print(f"start: step={state.step} steps_left={state.steps_left} "
          f"tip={state.tip_pos} grasp={state.grasp_point} "
          f"desired={state.desired_goal} yaw={state.object_yaw}")

    g = state.grasp_point
    desired = state.desired_goal

    if g is None:
        # pure reach
        robo.move_to(list(desired), gripper=1.0, step_clip=0.8 * u)
        return

    def hover_and_grasp(g, oyaw):
        # hover above grasp point
        robo.move_to([g[0], g[1], g[2] + 2.5 * u], gripper=1.0,
                     target_yaw=oyaw, step_clip=0.8 * u)
        # slow descent
        robo.move_to([g[0], g[1], g[2]], gripper=1.0,
                     target_yaw=oyaw, step_clip=0.3 * u)
        grip = robo.set_gripper(True, steps=4)
        print(f"close: jaws {grip.jaw_opening_start:.3f}->{grip.jaw_opening_final:.3f} "
              f"blocked={grip.jaws_blocked}")
        # lift
        robo.move_to([g[0], g[1], g[2] + 3.5 * u], gripper=-1.0)
        return robo.state().holding

    try:
        oyaw = state.object_yaw
        holding = hover_and_grasp(g, oyaw)
        print(f"after lift: holding={holding} step={robo.state().step}")

        if not holding:
            # one retry
            s = robo.state()
            print(f"retry: steps_left={s.steps_left}")
            if s.steps_left < 15:
                print("not enough steps to retry, abort")
                return
            g2 = s.grasp_point if s.grasp_point is not None else g
            oyaw2 = s.object_yaw if s.object_yaw is not None else oyaw
            holding = hover_and_grasp(g2, oyaw2)
            print(f"after retry lift: holding={holding} step={robo.state().step}")
            if not holding:
                return

        # transport high, then descend
        high = g[2] + 3.5 * u
        s = robo.state()
        s_high_z = max(high, desired[2] + 3.5 * u)
        robo.move_to([desired[0], desired[1], s_high_z], gripper=-1.0,
                     step_clip=0.8 * u)
        robo.move_to([desired[0], desired[1], desired[2]], gripper=-1.0,
                     step_clip=0.4 * u)
        print(f"at goal: step={robo.state().step} goal_dist={robo.state().goal_dist}")
        robo.set_gripper(False, steps=4)
        print(f"released: success={robo.state().success}")
    except BaseException as e:
        # EpisodeFinished on success, or stop on budget; just return
        print(f"stop: {type(e).__name__}")
        return
