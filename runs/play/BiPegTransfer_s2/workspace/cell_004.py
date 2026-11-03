s0 = robo.state(0); s1 = robo.state(1)
gp0 = s0.grasp_point; obj = s0.object_pos
print("step", s0.step, "left", s0.steps_left, "gp0", tuple(round(v,3) for v in gp0),
      "obj", tuple(round(v,3) for v in obj), "yaw0", round(s0.object_yaw,3), "tip0yaw", round(s0.tip_euler[2],3))

# 1. arm0 descends vertically onto its live grasp point
m = robo.move_to([gp0[0], gp0[1], gp0[2]], gripper=1.0, arm=0,
                 target_yaw=s0.object_yaw, step_clip=0.5*u, max_steps=7)
rep("a0 descend", m, 0)
# 2. close arm0 while arm1 still holds
if not robo.done:
    gr0 = robo.set_gripper(True, arm=0, steps=3)
    print("a0 close: jaw", round(gr0.jaw_opening_start,3), "->", round(gr0.jaw_opening_final,3),
          "blocked", gr0.jaws_blocked, "step", robo.state(0).step)

if not robo.done:
    s0 = robo.state(0); s1 = robo.state(1)
    off = np.array(s0.tip_pos) - np.array(s0.object_pos)
    dg = np.array(s0.desired_goal)
    tgt = dg + off
    tgt[2] = s0.tip_pos[2] + 1.2*u          # carry height: small lift, never descend onto the peg
    t1 = [s1.tip_pos[0], s1.tip_pos[1], 3.720]
    print("live offset", np.round(off,4), "a0 target", np.round(tgt,4), "a1 retreat", t1)
    r = robo.move_to_both([float(x) for x in tgt], -1.0, t1, 1.0,
                          step_clip=0.6*u, max_steps=8)
    rep("a0 deliver", r.first, 0); rep("a1 retreat", r.second, 1)
    print("holding0", robo.state(0).holding, "holding1", robo.state(1).holding,
          "obj", tuple(round(v,3) for v in robo.state(0).object_pos),
          "goal_dist", round(robo.state(0).goal_dist,4), "step", robo.state(0).step)