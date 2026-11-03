s = robo.state(0)
b = list(s.object_pos); g = list(s.desired_goal)
z = b[2] + 0.015          # proven grasp height (jaw straddle level)
x = b[0]
stage = [x, b[1] + 0.055, z]
print("obj", [round(v,4) for v in b], "goal", g, "stage", [round(v,4) for v in stage], "tip", [round(v,4) for v in s.tip_pos], "left", s.steps_left)
mv = robo.move_to(stage, -1.0, arm=0, step_clip=0.04, max_steps=6)
st = robo.state(0)
print("STAGE reached=%s dist=%.4f used=%d step=%d left=%d tip=%s" % (mv.reached, mv.final_dist, mv.steps_used, st.step, st.steps_left, [round(v,4) for v in st.tip_pos]))
for i in range(5):
    st = robo.state(0)
    b = list(st.object_pos)
    ey = b[1] - g[1]
    if abs(ey) < 0.006:
        print("y aligned, ey=%.4f" % ey); break
    if st.steps_left < 5 or st.success:
        print("stop: left=%d success=%s" % (st.steps_left, st.success)); break
    d = min(0.040 if i == 0 else 0.025, max(0.006, ey))
    tgt = [st.tip_pos[0], st.tip_pos[1] - d, st.tip_pos[2]]
    try:
        m = robo.move_to(tgt, -1.0, arm=0, step_clip=0.02, max_steps=3)
    except BaseException as e:
        print("EpisodeFinished in push:", type(e).__name__); break
    st2 = robo.state(0)
    print("PUSH i=%d d=%.4f reached=%s used=%d obj=%s ey=%.4f step=%d left=%d" % (
        i, d, m.reached, m.steps_used, [round(v,4) for v in st2.object_pos], st2.object_pos[1]-g[1], st2.step, st2.steps_left))
    if st2.success or st2.terminated:
        print("SUCCESS flag after push"); break
st = robo.state(0)
print("FINAL goal_dist=%.4f achieved=%s success=%s terminated=%s left=%d tip=%s" % (
    st.goal_dist, [round(v,4) for v in st.achieved_goal], st.success, st.terminated, st.steps_left, [round(v,4) for v in st.tip_pos]))