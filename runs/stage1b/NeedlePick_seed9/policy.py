import math

def run(robo):
    s = robo.state()
    u = 0.01 * s.world_scale
    print("start step", s.step, "steps_left", s.steps_left,
          "tip", s.tip_pos, "grasp", s.grasp_point, "goal", s.desired_goal)

    def lift_and_check(gz):
        robo.move_to([g[0], g[1], gz + 3.5 * u], gripper=-1.0)
        return robo.state().holding

    if s.grasp_point is None:
        # pure reach
        dg = s.desired_goal
        robo.move_to([dg[0], dg[1], dg[2] + 2.5 * u], gripper=1.0, step_clip=0.8 * u)
        robo.move_to([dg[0], dg[1], dg[2]], gripper=1.0, step_clip=0.3 * u)
        print("done reach, dist", robo.state().goal_dist)
        return

    g = list(s.grasp_point)
    dg = list(s.desired_goal)

    def attempt(oy):
        print("hover+turn yaw", oy)
        robo.move_to([g[0], g[1], g[2] + 2.5 * u], gripper=1.0,
                     target_yaw=oy, step_clip=0.8 * u)
        print("descend")
        robo.move_to([g[0], g[1], g[2]], gripper=1.0,
                     target_yaw=oy, step_clip=0.3 * u)
        gr = robo.set_gripper(True, steps=4)
        print("closed jaw", gr.jaw_opening_final, "blocked", gr.jaws_blocked)
        return gr

    gr = attempt(s.object_yaw)
    held = lift_and_check(g[2])
    print("holding after lift1:", held, "step", robo.state().step)

    if not held:
        st = robo.state()
        if st.steps_left < 20 or st.terminated:
            print("no budget for retry")
            return
        robo.set_gripper(False, steps=3)
        gr = attempt(st.object_yaw)
        held = lift_and_check(g[2])
        print("holding after lift2:", held)

    if not held:
        print("grasp failed")
        return

    high = g[2] + 3.5 * u
    print("translate high to goal")
    robo.move_to([dg[0], dg[1], high], gripper=-1.0, step_clip=0.8 * u)
    print("descend to goal")
    robo.move_to([dg[0], dg[1], dg[2]], gripper=-1.0, step_clip=0.4 * u)
    robo.set_gripper(False, steps=4)
    print("released, dist", robo.state().goal_dist)
