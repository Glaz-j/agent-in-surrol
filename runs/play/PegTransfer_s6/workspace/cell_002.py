s = robo.state()
u = 0.01 * s.world_scale
print("STEP", s.step, "LEFT", s.steps_left, "holding", s.holding, "jaw", round(s.jaw_opening,3))
pp = s.place_point
dg = s.desired_goal
high = s.tip_pos[2]
print("place", tuple(round(v,4) for v in pp), "desired", tuple(round(v,4) for v in dg), "carry_z", round(high,4))

r = robo.move_to([pp[0], pp[1], high], -1.0, step_clip=0.7*u, max_steps=12)
print("CARRY reached=%s dist=%.4f steps=%d term=%s" % (r.reached, r.final_dist, r.steps_used, r.terminated))

s = robo.state()
print("AFTER CARRY step", s.step, "left", s.steps_left, "holding", s.holding)
print(" tip", tuple(round(v,4) for v in s.tip_pos))
print(" obj", tuple(round(v,4) for v in s.object_pos))
print(" goal_dist", round(s.goal_dist,4))

# correct lateral aim: want block BASE over desired_goal x/y
for it in range(2):
    s = robo.state()
    if not s.holding:
        print("LOST THE BLOCK"); break
    ex = dg[0] - s.object_pos[0]
    ey = dg[1] - s.object_pos[1]
    n = math.hypot(ex, ey)
    print("CORR iter", it, "xy err", round(ex,4), round(ey,4), "norm", round(n,4), "left", s.steps_left)
    if n <= 0.003:
        break
    rc = robo.move_to([s.tip_pos[0]+ex, s.tip_pos[1]+ey, s.tip_pos[2]], -1.0, step_clip=0.7*u, max_steps=8)
    print("  corr_move reached=%s dist=%.4f steps=%d term=%s" % (rc.reached, rc.final_dist, rc.steps_used, rc.terminated))
    s2 = robo.state()
    print("  now obj", tuple(round(v,4) for v in s2.object_pos), "goal_dist", round(s2.goal_dist,4), "left", s2.steps_left)
    if rc.terminated or s2.terminated:
        break

s = robo.state()
if not s.terminated and not s.truncated:
    print("PRE-RELEASE holding=%s left=%d goal_dist=%.4f" % (s.holding, s.steps_left, s.goal_dist))
    gr = robo.set_gripper(False, steps=6)
    print("RELEASE steps=%d term=%s trunc=%s" % (gr.steps_used, gr.terminated, gr.truncated))

sf = robo.state()
print("FINAL step", sf.step, "left", sf.steps_left, "success", sf.success, "terminated", sf.terminated)
print(" obj", tuple(round(v,4) for v in sf.object_pos), "goal_dist", round(sf.goal_dist,4), "holding", sf.holding)
"phaseB done"