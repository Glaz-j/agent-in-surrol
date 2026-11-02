def run(robo):
    import math

    def u_of(s):
        return 0.01 * s.world_scale

    s = robo.state()
    u = u_of(s)
    print("start tip=%s grasp=%s desired=%s steps_left=%d"
          % (s.tip_pos, s.grasp_point, s.desired_goal, s.steps_left))

    if s.grasp_point is None:
        # pure reach
        robo.move_to(list(s.desired_goal), gripper=1.0, step_clip=0.8 * u)
        return

    g = list(s.grasp_point)
    d = list(s.desired_goal)
    high = g[2] + 3.5 * u

    def attempt():
        # hover above grasp point and align yaw
        s2 = robo.state()
        yaw = s2.object_yaw
        gg = list(s2.grasp_point)
        hh = gg[2] + 2.5 * u
        robo.move_to([gg[0], gg[1], hh], gripper=1.0,
                     target_yaw=yaw, step_clip=0.8 * u)
        # slow descent
        robo.move_to([gg[0], gg[1], gg[2]], gripper=1.0,
                     target_yaw=yaw, step_clip=0.3 * u, max_steps=20)
        grip = robo.set_gripper(True, steps=4)
        # lift
        lift_z = gg[2] + 3.5 * u
        robo.move_to([gg[0], gg[1], lift_z], gripper=-1.0,
                     step_clip=0.4 * u, max_steps=10)
        return robo.state().holding, gg, lift_z

    holding, gg, lift_z = attempt()
    print("after first grasp holding=%s steps_left=%d"
          % (holding, robo.state().steps_left))

    if not holding:
        s3 = robo.state()
        if s3.steps_left < 20:
            print("no budget for retry")
            return
        # open, back above, retry once
        robo.set_gripper(False, steps=3)
        holding, gg, lift_z = attempt()
        print("after retry holding=%s steps_left=%d"
              % (holding, robo.state().steps_left))
        if not holding:
            return

    # transport
    s4 = robo.state()
    d = list(s4.desired_goal)
    # translate high then descend
    robo.move_to([d[0], d[1], lift_z], gripper=-1.0,
                 step_clip=0.8 * u, max_steps=20)
    robo.move_to([d[0], d[1], d[2]], gripper=-1.0,
                 step_clip=0.4 * u, max_steps=15)
    robo.set_gripper(False, steps=4)
    print("done release, goal_dist=%s" % (robo.state().goal_dist,))
