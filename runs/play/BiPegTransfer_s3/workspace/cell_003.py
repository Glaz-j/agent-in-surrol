u = 0.01 * robo.world_scale
HANDOFF_Y = 0.020

s0, s1 = robo.state(0), robo.state(1)
G1 = list(s1.grasp_point)
print("re-pick start: step=%d left=%d G1=%s tip1=%s jaw1=%.3f" % (
    s0.step, s0.steps_left, [round(v,4) for v in G1], [round(v,4) for v in s1.tip_pos], s1.jaw_opening))

# A: lateral to hover above the block, JAWS OPEN
A = robo.move_to([G1[0], G1[1], G1[2] + 0.06], 1.0, arm=1, step_clip=1.0*u, max_steps=5)
print("A hover: reached=%s d=%.4f steps=%d tip=%s" % (A.reached, A.final_dist, A.steps_used, [round(v,4) for v in A.final_xyz]))

# B: vertical descent onto the grasp point, JAWS STILL OPEN
B = robo.move_to([G1[0], G1[1], G1[2]], 1.0, arm=1, step_clip=0.6*u, max_steps=4)
print("B desc : reached=%s d=%.4f steps=%d tip=%s jaw=%.3f" % (B.reached, B.final_dist, B.steps_used,
       [round(v,4) for v in B.final_xyz], robo.state(1).jaw_opening))

# C: close on the block
C = robo.set_gripper(True, arm=1, steps=3)
print("C close: jaw %.3f->%.3f blocked=%s constraint=%s" % (C.jaw_opening_start, C.jaw_opening_final, C.jaws_blocked, C.grasp_constraint))

# D: vertical lift -> creates the rigid constraint
s1 = robo.state(1)
D = robo.move_to([s1.tip_pos[0], s1.tip_pos[1], s1.tip_pos[2] + 0.10], -1.0, arm=1, step_clip=0.7*u, max_steps=5)
s0, s1 = robo.state(0), robo.state(1)
print("D lift : reached=%s d=%.4f steps=%d holding1=%s obj=%s G0=%s" % (D.reached, D.final_dist, D.steps_used,
       s1.holding, [round(v,4) for v in s0.object_pos], [round(v,4) for v in s0.grasp_point]))
print("   step=%d left=%d" % (s0.step, s0.steps_left))

if s1.holding:
    dy = HANDOFF_Y - s0.grasp_point[1]
    E = robo.move_to([s1.tip_pos[0], s1.tip_pos[1] + dy, s1.tip_pos[2]], -1.0, arm=1, step_clip=0.7*u, max_steps=8)
    s0, s1 = robo.state(0), robo.state(1)
    print("E carry: reached=%s d=%.4f steps=%d holding1=%s dy=%.4f" % (E.reached, E.final_dist, E.steps_used, s1.holding, dy))
    print("   G0=%s G1=%s ach=%s" % ([round(v,4) for v in s0.grasp_point], [round(v,4) for v in s1.grasp_point], [round(v,4) for v in s0.achieved_goal]))
    print("   tip0=%s tip1=%s" % ([round(v,4) for v in s0.tip_pos], [round(v,4) for v in s1.tip_pos]))
    print("   step=%d left=%d" % (s0.step, s0.steps_left))
else:
    print("GRASP FAILED")