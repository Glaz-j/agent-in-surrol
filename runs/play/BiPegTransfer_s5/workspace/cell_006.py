def st(): 
    return robo.state(0), robo.state(1)

# 1) psm2 opens and retreats upward/away
m4 = robo.move_to([g1[0], -0.10, 3.72], 1.0, arm=1, step_clip=1.0*u, max_steps=4)
sa, sb = st()
print("psm2 retreat reached", m4.reached, "steps", m4.steps_used, "| arm0 holding", sa.holding, "arm1 holding", sb.holding)
print("arm0 tip", tuple(round(v,4) for v in sa.tip_pos), "grasp", tuple(round(v,4) for v in sa.grasp_point))
print("step", sa.step, "left", sa.steps_left, "done", robo.done)

if not robo.done and sa.holding:
    cz = sa.tip_pos[2]
    tgt = [s0c.place_point[0], s0c.place_point[1], cz]
    m5 = robo.move_to(tgt, -1.0, arm=0, step_clip=1.0*u, max_steps=4)
    sa, sb = st()
    print("psm1 carry reached", m5.reached, "dist", round(m5.final_dist,4), "final", tuple(round(v,4) for v in m5.final_xyz),
          "steps", m5.steps_used, "holding", sa.holding, "goal_dist", round(sa.goal_dist,4))
    print("step", sa.step, "left", sa.steps_left, "done", robo.done)
    if not robo.done:
        gr1 = robo.set_gripper(False, arm=0, steps=6)
        sa, sb = st()
        print("release: jaw", round(gr1.jaw_opening_start,3), "->", round(gr1.jaw_opening_final,3))
        print("FINAL goal_dist", round(sa.goal_dist,4), "done", robo.done, "step", sa.step, "left", sa.steps_left)
        print("object", tuple(round(v,4) for v in sa.object_pos), "achieved", tuple(round(v,4) for v in sa.achieved_goal), "desired", tuple(round(v,4) for v in sa.desired_goal))
else:
    print("NO TRANSFER")