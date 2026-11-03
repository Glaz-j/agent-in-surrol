s2 = robo.state()
u = 0.01 * s2.world_scale
px, py, pz = s2.place_point
carry_z = s2.tip_pos[2]
print("carry: from", [round(v,4) for v in s2.tip_pos], "-> x,y", round(px,4), round(py,4), "at z", round(carry_z,4))

try:
    # Phase 5: lateral carry at constant height, jaws held closed
    m4 = robo.move_to([px, py, carry_z], -1.0, step_clip=0.8*u, max_steps=10)
    print("carry:", m4.reached, round(m4.final_dist,4), "steps", m4.steps_used, "term", m4.terminated)
    # Phase 6: rise to the goal point
    if not robo.done:
        m5 = robo.move_to([px, py, pz], -1.0, step_clip=0.4*u, max_steps=8)
        print("to-goal:", m5.reached, round(m5.final_dist,4), "steps", m5.steps_used, "term", m5.terminated)
    # Phase 7: release
    if not robo.done:
        gr2 = robo.set_gripper(False, steps=4)
        print("release: jaw", round(gr2.jaw_opening_final,3), "term", gr2.terminated)
except BaseException as e:
    print("stopped early:", type(e).__name__, e)

s3 = robo.state()
print("FINAL holding", s3.holding, "goal_dist", round(s3.goal_dist,4), "success", s3.success, "terminated", s3.terminated, "step", s3.step, "left", s3.steps_left, "object", [round(v,4) for v in s3.object_pos])