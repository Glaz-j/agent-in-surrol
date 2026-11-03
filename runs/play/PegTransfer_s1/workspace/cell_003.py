import math
def fmt(m): return f"reached={m.reached} dist={m.final_dist:.4f} steps={m.steps_used} final={tuple(round(v,4) for v in m.final_xyz)}"
s = robo.state(); u = 0.01*s.world_scale
p = list(s.place_point); high_z = s.tip_pos[2]
print("carry target:", [round(p[0],4), round(p[1],4), round(high_z,4)], "from", tuple(round(v,4) for v in s.tip_pos))
r4 = robo.move_to([p[0], p[1], high_z], -1.0, step_clip=0.7*u, max_steps=17)
print("5 carry:", fmt(r4))
if r4.reached:
    rel = robo.set_gripper(False, steps=6)
    print("6 release: jaw_start=%.3f jaw_final=%.3f steps=%d" % (rel.jaw_opening_start, rel.jaw_opening_final, rel.steps_used))
    s3 = robo.state()
    print("FINAL: step=%d left=%d holding=%s goal_dist=%.4f success=%s term=%s trunc=%s" % (s3.step, s3.steps_left, s3.holding, s3.goal_dist, s3.success, s3.terminated, s3.truncated))
    print("achieved:", tuple(round(v,4) for v in s3.achieved_goal), "desired:", tuple(round(v,4) for v in s3.desired_goal))
    print("object_pos:", tuple(round(v,4) for v in s3.object_pos), "object_yaw:", round(s3.object_yaw,4))
else:
    s3 = robo.state()
    print("CARRY STALLED: step=%d left=%d tip=%s achieved=%s" % (s3.step, s3.steps_left, tuple(round(v,4) for v in s3.tip_pos), tuple(round(v,4) for v in s3.achieved_goal)))