def run(robo):
    s = robo.state()
    u = 0.01 * s.world_scale
    g = s.grasp_point
    dx, dy, dz = s.desired_goal

    if g is None:
        # pure reach
        robo.move_to([dx, dy, dz + 2.5 * u], gripper=1.0, step_clip=0.8 * u)
        robo.move_to([dx, dy, dz], gripper=1.0, step_clip=0.3 * u)
        return

    high = g[2] + 3.5 * u

    print("phase: hover")
    robo.move_to([g[0], g[1], g[2] + 2.5 * u], gripper=1.0,
                 target_yaw=s.object_yaw, step_clip=0.8 * u)

    print("phase: descend")
    robo.move_to([g[0], g[1], g[2]], gripper=1.0,
                 target_yaw=s.object_yaw, step_clip=0.3 * u)

    print("phase: close")
    robo.set_gripper(True, steps=4)

    print("phase: lift")
    robo.move_to([g[0], g[1], high], gripper=-1.0)

    s = robo.state()
    if not s.holding:
        print("grasp missed, retry")
        if s.steps_left < 20:
            print("not enough steps to retry")
            return
        robo.set_gripper(False, steps=3)
        robo.move_to([g[0], g[1], g[2] + 2.5 * u], gripper=1.0,
                     target_yaw=s.object_yaw, step_clip=0.8 * u)
        robo.move_to([g[0], g[1], g[2]], gripper=1.0,
                     target_yaw=s.object_yaw, step_clip=0.3 * u)
        robo.set_gripper(True, steps=4)
        robo.move_to([g[0], g[1], high], gripper=-1.0)
        s = robo.state()
        if not s.holding:
            print("retry failed")
            return

    print("phase: translate high")
    robo.move_to([dx, dy, high], gripper=-1.0, step_clip=0.8 * u)

    print("phase: descend to goal")
    robo.move_to([dx, dy, dz], gripper=-1.0, step_clip=0.4 * u)

    print("phase: release")
    robo.set_gripper(False, steps=4)
