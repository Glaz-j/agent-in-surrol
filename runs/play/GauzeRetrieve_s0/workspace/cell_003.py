def safe(fn, *a, **k):
    try:
        return fn(*a, **k)
    except BaseException as e:
        print("RAISED", type(e).__name__, e)
        return None

s = robo.state()
tgt = [s.tip_pos[i] + (s.desired_goal[i] - s.achieved_goal[i]) for i in range(3)]
print("carry target:", [round(v,5) for v in tgt])

r = safe(robo.move_to, tgt, -1.0, step_clip=0.6*u)
if r is not None:
    print("carry:", r.reached, round(r.final_dist,4), "steps", r.steps_used, "term", r.terminated)

s = robo.state()
print("after carry -> holding:", s.holding, "goal_dist:", round(s.goal_dist,5),
      "term:", s.terminated, "left:", s.steps_left,
      "obj:", [round(v,4) for v in s.object_pos])

if not robo.done:
    g2 = safe(robo.set_gripper, False, steps=4)
    if g2 is not None:
        print("release: jaw", round(g2.jaw_opening_final,3))
    s = robo.state()
    print("after release -> goal_dist:", round(s.goal_dist,5), "term:", s.terminated,
          "holding:", s.holding, "left:", s.steps_left,
          "obj:", [round(v,4) for v in s.object_pos])

print("DONE?", robo.done)