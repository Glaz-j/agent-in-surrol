import math
w = lambda a: (a + math.pi) % (2*math.pi) - math.pi

s = robo.state()
u = 0.01 * s.world_scale
g = list(s.grasp_point)
oy = s.object_yaw
y0 = s.tip_euler[2]
ty = min([oy, oy + math.pi], key=lambda t: abs(w(t - y0)))
high = g[2] + 3.5*u
print("PLAN grasp", [round(v,4) for v in g], "yaw ->", round(ty,4), "(delta", round(w(ty-y0),3), ") high", round(high,4))

# --- Phase 1: hover above grasp point, aligning yaw on the way ---
m1 = robo.move_to([g[0], g[1], g[2] + 2.5*u], gripper=1.0, target_yaw=ty,
                  step_clip=1.0*u, max_steps=12)
s = robo.state()
print("HOVER reached=%s dist=%.4f steps=%d yaw_ok=%s yaw_err=%.3f tip=%s yaw=%.3f left=%d"
      % (m1.reached, m1.final_dist, m1.steps_used, m1.angle_reached, m1.angle_error,
         [round(v,4) for v in s.tip_pos], s.tip_euler[2], s.steps_left))

ok = m1.reached
if ok:
    # --- Phase 2: slow vertical descent onto the grasp point ---
    m2 = robo.move_to(g, gripper=1.0, target_yaw=ty, step_clip=0.4*u, max_steps=12)
    s = robo.state()
    print("DESCEND reached=%s dist=%.4f steps=%d yaw_ok=%s left=%d"
          % (m2.reached, m2.final_dist, m2.steps_used, m2.angle_reached, s.steps_left))
    ok = m2.reached

if ok:
    # --- Phase 3: close jaws ---
    gr = robo.set_gripper(True, steps=4)
    s = robo.state()
    print("CLOSE jaw_start=%.3f jaw_final=%.3f blocked=%s constraint=%s left=%d"
          % (gr.jaw_opening_start, gr.jaw_opening_final, gr.jaws_blocked, gr.grasp_constraint, s.steps_left))
    # --- Phase 4: lift straight up, gripper held closed ---
    m3 = robo.move_to([g[0], g[1], high], gripper=-1.0, step_clip=0.5*u, max_steps=12)
    s = robo.state()
    print("LIFT reached=%s dist=%.4f steps=%d left=%d" % (m3.reached, m3.final_dist, m3.steps_used, s.steps_left))
    print("  holding=%s object_pos=%s achieved=%s goal_dist=%.4f"
          % (s.holding, [round(v,4) for v in s.object_pos] if s.object_pos else None,
             [round(v,4) for v in s.achieved_goal], s.goal_dist))
    if s.holding and s.achieved_goal and s.tip_pos:
        D = [s.achieved_goal[i] - s.tip_pos[i] for i in range(3)]
        print("  live object-minus-tip offset:", [round(v,4) for v in D])
        G = s.desired_goal; P = s.place_point
        tgt = [G[0] - D[0], G[1] - D[1], high]
        print("  live-corrected carry target:", [round(v,4) for v in tgt], " place_point:", [round(v,4) for v in P])