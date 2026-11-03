import math
u = 0.01 * robo.world_scale

def wrap_near(a, ref):
    def d(x): return abs(math.atan2(math.sin(x - ref), math.cos(x - ref)))
    best = a
    for k in (-1, 0, 1):
        c = a + k * math.pi
        if d(c) < d(best):
            best = c
    return best

s0, s1 = robo.state(0), robo.state(1)
G0i, G1 = s0.grasp_point, s1.grasp_point
ty0 = wrap_near(s0.object_yaw, s0.tip_euler[2])
ty1 = wrap_near(s1.object_yaw, s1.tip_euler[2])
HANDOFF_Y = 0.030
a0_tgt = [G0i[0], HANDOFF_Y, 3.663]
a1_tgt = [G1[0], G1[1], G1[2] + 0.075]
print("P0 targets a0=%s a1=%s yaws = %.3f / %.3f" % (
    [round(v,4) for v in a0_tgt], [round(v,4) for v in a1_tgt], ty0, ty1))

# --- Phase 1: both arms travel to hover, yaw-aligned ---
r = robo.move_to_both(a0_tgt, 1.0, a1_tgt, 1.0,
                      target_angle0=ty0, target_angle1=ty1,
                      step_clip=1.0*u, max_steps=20)
print("P1 a0: reached=%s dist=%.4f steps=%d ang_ok=%s ang_err=%.3f" %
      (r.first.reached, r.first.final_dist, r.first.steps_used, r.first.angle_reached, r.first.angle_error))
print("P1 a1: reached=%s dist=%.4f steps=%d ang_ok=%s ang_err=%.3f" %
      (r.second.reached, r.second.final_dist, r.second.steps_used, r.second.angle_reached, r.second.angle_error))
print("   step=%d left=%d" % (robo.state(0).step, robo.state(0).steps_left))

# --- Phase 2: psm2 vertical descent onto its grasp point ---
s1 = robo.state(1)
d = robo.move_to([G1[0], G1[1], G1[2]], -1.0, arm=1,
                 step_clip=0.5*u, max_steps=10)
print("P2 descend: reached=%s dist=%.4f steps=%d tip=%s" %
      (d.reached, d.final_dist, d.steps_used, [round(v,4) for v in d.final_xyz]))

# --- Phase 3: close psm2 jaws ---
g = robo.set_gripper(True, arm=1, steps=3)
print("P3 close: jaw %.3f->%.3f blocked=%s constraint=%s" %
      (g.jaw_opening_start, g.jaw_opening_final, g.jaws_blocked, g.grasp_constraint))

# --- Phase 4: vertical lift to create the rigid constraint ---
s1 = robo.state(1)
lift_t = [s1.tip_pos[0], s1.tip_pos[1], s1.tip_pos[2] + 0.10]
L = robo.move_to(lift_t, -1.0, arm=1, step_clip=0.7*u, max_steps=10)
s0, s1 = robo.state(0), robo.state(1)
print("P4 lift: reached=%s dist=%.4f steps=%d holding1=%s obj=%s" %
      (L.reached, L.final_dist, L.steps_used, s1.holding,
       [round(v,4) for v in s0.object_pos]))
print("   step=%d left=%d" % (s0.step, s0.steps_left))

# --- Phase 5: carry to the midline (closed-loop on arm0's grasp point) ---
s0, s1 = robo.state(0), robo.state(1)
dy = HANDOFF_Y - s0.grasp_point[1]
carry_t = [s1.tip_pos[0], s1.tip_pos[1] + dy, s1.tip_pos[2]]
C = robo.move_to(carry_t, -1.0, arm=1, step_clip=0.7*u, max_steps=12)
s0, s1 = robo.state(0), robo.state(1)
print("P5 carry: reached=%s dist=%.4f steps=%d holding1=%s" %
      (C.reached, C.final_dist, C.steps_used, s1.holding))
print("   G0 now=%s  G1 now=%s  obj_yaw0=%.3f obj_yaw1=%.3f" % (
    [round(v,4) for v in s0.grasp_point], [round(v,4) for v in s1.grasp_point],
    s0.object_yaw, s1.object_yaw))
print("   tip0=%s tip1=%s" % ([round(v,4) for v in s0.tip_pos], [round(v,4) for v in s1.tip_pos]))
print("   step=%d left=%d achieved=%s" % (s0.step, s0.steps_left, [round(v,4) for v in s0.achieved_goal]))