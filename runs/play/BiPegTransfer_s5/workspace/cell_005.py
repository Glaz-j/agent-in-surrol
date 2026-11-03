gp0 = s0c.grasp_point
md = robo.move_to(list(gp0), 1.0, arm=0, step_clip=0.5*u, max_steps=6)
print("desc0 reached", md.reached, "dist", round(md.final_dist,4), "final", tuple(round(v,4) for v in md.final_xyz), "steps", md.steps_used)
gr0 = robo.set_gripper(True, arm=0, steps=3)
print("close0: jaw", round(gr0.jaw_opening_start,3), "->", round(gr0.jaw_opening_final,3), "blocked", gr0.jaws_blocked, "constraint", gr0.grasp_constraint)
sa = robo.state(0); sb = robo.state(1)
print("arm0 holding", sa.holding, "arm1 holding", sb.holding, "step", sa.step, "left", sa.steps_left)