import math
s = robo.state()
u = 0.01 * s.world_scale
assert s.holding, "not holding!"
D = [s.achieved_goal[i] - s.tip_pos[i] for i in range(3)]
G = s.desired_goal; P = s.place_point; high = s.tip_pos[2]
tx, ty_ = G[0] - D[0], G[1] - D[1]
if abs(tx - P[0]) > 0.03 or abs(ty_ - P[1]) > 0.03:
    print("live correction deviates from place_point -> using place_point")
    tx, ty_ = P[0], P[1]
print("CARRY from", [round(v,4) for v in s.tip_pos], "to", [round(tx,4), round(ty_,4), round(high,4)], "left", s.steps_left)
m4 = robo.move_to([tx, ty_, high], gripper=-1.0, step_clip=0.8*u, max_steps=12)
s = robo.state()
print("CARRY reached=%s dist=%.4f steps=%d left=%d tip=%s obj=%s holding=%s"
      % (m4.reached, m4.final_dist, m4.steps_used, s.steps_left,
         [round(v,4) for v in s.tip_pos], [round(v,4) for v in s.object_pos], s.holding))

# Release at transport height and let the block settle onto the peg
gr = robo.set_gripper(False, steps=6)
s = robo.state()
print("RELEASE jaw_start=%.3f jaw_final=%.3f left=%d" % (gr.jaw_opening_start, gr.jaw_opening_final, s.steps_left))
print("  holding=%s obj=%s achieved=%s goal_dist=%.5f success=%s done=%s"
      % (s.holding, [round(v,4) for v in s.object_pos], [round(v,4) for v in s.achieved_goal],
         s.goal_dist, s.success, robo.done))