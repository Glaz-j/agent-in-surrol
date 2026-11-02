import math

def run(robo):
    s = robo.state()
    u = 0.01 * s.world_scale
    print("start tip=%s goal=%s dist=%.4f steps_left=%d" % (
        tuple(round(v, 4) for v in s.tip_pos),
        tuple(round(v, 4) for v in s.desired_goal),
        s.goal_dist, s.steps_left))

    tx, ty, tz = s.desired_goal

    # Pure reach task: no object. Fly to the goal, hovering above first then
    # descending, to avoid dragging the tip through anything.
    hover_z = tz + 2.5 * u
    print("hover")
    robo.move_to([tx, ty, hover_z], gripper=1.0, step_clip=0.8 * u,
                 max_steps=20)

    s = robo.state()
    if s.terminated or s.truncated:
        return

    print("descend")
    m = robo.move_to([tx, ty, tz], gripper=1.0, step_clip=0.4 * u,
                     max_steps=20)
    print("descend reached=%s final_dist=%.4f" % (m.reached, m.final_dist))

    s = robo.state()
    print("end dist=%.4f success=%s" % (s.goal_dist, s.success))

    # If not within tolerance yet, make a fine correction pass.
    if not (s.terminated or s.truncated):
        if s.goal_dist > 0.1 * u:
            dx, dy, dz = s.tip_to_goal
            print("fine correction")
            robo.move_to([s.tip_pos[0] + dx,
                          s.tip_pos[1] + dy,
                          s.tip_pos[2] + dz],
                         gripper=1.0, step_clip=0.3 * u, max_steps=15)
