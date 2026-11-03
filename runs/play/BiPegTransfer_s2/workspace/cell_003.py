s = robo.state(1)
g1 = s.grasp_point
# descend onto arm1 grasp point
m = robo.move_to([g1[0], g1[1], g1[2]], gripper=1.0, arm=1,
                 target_yaw=robo.state(1).object_yaw, step_clip=0.5*u, max_steps=8)
rep("a1 descend", m, 1)
gr = robo.set_gripper(True, arm=1, steps=3)
print("a1 close: jaw", round(gr.jaw_opening_start,3), "->", round(gr.jaw_opening_final,3),
      "blocked", gr.jaws_blocked, "constraint", gr.grasp_constraint, "step", robo.state(0).step)
# lift straight up to set the grasp constraint
m = robo.move_to([g1[0], g1[1], g1[2] + 1.8*u], gripper=-1.0, arm=1,
                 target_yaw=robo.state(1).object_yaw, step_clip=0.6*u, max_steps=6)
rep("a1 lift", m, 1)
print("holding1:", robo.state(1).holding, "obj", tuple(round(v,3) for v in robo.state(1).object_pos))

if robo.state(1).holding:
    tgt = [robo.state(1).tip_pos[0], 0.0, robo.state(1).tip_pos[2]]
    m = robo.move_to(tgt, gripper=-1.0, arm=1, step_clip=0.7*u, max_steps=10)
    rep("a1 carry", m, 1)
    print("holding1 after carry:", robo.state(1).holding)
    print("obj", tuple(round(v,3) for v in robo.state(1).object_pos),
          "gp0", tuple(round(v,3) for v in robo.state(0).grasp_point),
          "gp1", tuple(round(v,3) for v in robo.state(1).grasp_point),
          "yaw0", round(robo.state(0).object_yaw,3), "step", robo.state(0).step, "left", robo.state(0).steps_left)