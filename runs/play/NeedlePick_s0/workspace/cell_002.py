gp = list(robo.state().grasp_point)
m2 = robo.move_to(gp, gripper=1.0, target_yaw=robo.state().object_yaw, step_clip=0.4*u, max_steps=12)
print("descent -> reached", m2.reached, "dist", round(m2.final_dist,4), "steps", m2.steps_used,
      "ang_err", round(m2.angle_error,4), m2.angle_reached, "term", m2.terminated)
if m2.reached and not robo.done:
    gr = robo.set_gripper(True, arm=0, steps=4)
    print("grip -> jaw", round(gr.jaw_opening_final,3), "blocked", gr.jaws_blocked,
          "constraint", gr.grasp_constraint, "steps", gr.steps_used, "term", gr.terminated)
    high = [gp[0], gp[1], gp[2] + 3.5*u]
    m3 = robo.move_to(high, gripper=-1.0, step_clip=0.4*u, max_steps=14)
    print("lift -> reached", m3.reached, "dist", round(m3.final_dist,4), "steps", m3.steps_used, "term", m3.terminated)
    s3 = robo.state()
    print("holding", s3.holding, "jaw", round(s3.jaw_opening,3), "left", s3.steps_left)
    print("tip", tuple(round(v,4) for v in s3.tip_pos))
    print("achieved", tuple(round(v,4) for v in s3.achieved_goal), "desired", tuple(round(v,4) for v in s3.desired_goal), "goal_dist", round(s3.goal_dist,4))