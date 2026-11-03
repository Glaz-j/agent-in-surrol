a = robo.state(0)
# Try to drive psm1 far below the suspected z floor at a different (x,y): if it still stops at ~3.526 the floor is global.
for tgt in ([2.78, 0.02, 3.30], [2.95, -0.01, 3.30]):
    try:
        r = robo.move_to(tgt, +1.0, arm=0, step_clip=0.05, max_steps=3)
        print("psm1 ->", tgt, "reached", r.reached, "final", tuple(round(v,4) for v in r.final_xyz), "dist", round(r.final_dist,4))
    except Exception as e:
        print("err", e)
a = robo.state(0); b = robo.state(1)
print("step", a.step, "left", a.steps_left)
print("tip0", tuple(round(v,4) for v in a.tip_pos), "tip1", tuple(round(v,4) for v in b.tip_pos))
print("needle link1", tuple(round(v,4) for v in a.achieved_goal), "goal", tuple(round(v,4) for v in a.desired_goal), "dist", round(a.goal_dist,4))
print("terminated", a.terminated, "truncated", a.truncated)