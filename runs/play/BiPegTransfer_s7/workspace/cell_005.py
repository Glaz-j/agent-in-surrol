g = [2.6, 0.065, 3.5405]
for i in range(3):
    st = robo.state(0)
    if st.success or st.terminated:
        print("SUCCESS/TERMINATED before iter", i); break
    ex = st.object_pos[0] - g[0]
    print("iter", i, "obj", [round(v,4) for v in st.object_pos], "ex", round(ex,4), "tip", [round(v,4) for v in st.tip_pos], "left", st.steps_left)
    if abs(ex) < 0.010:
        print("x close enough"); break
    d = min(0.032, max(0.008, ex))
    tgt = [st.tip_pos[0] - d, st.tip_pos[1], st.tip_pos[2]]
    try:
        m = robo.move_to(tgt, -1.0, arm=0, step_clip=0.032, max_steps=1)
    except BaseException as e:
        print("finished during push:", type(e).__name__); break
    st2 = robo.state(0)
    print("  push d=%.4f reached=%s used=%d obj=%s goal_dist=%.4f success=%s left=%d" % (
        d, m.reached, m.steps_used, [round(v,4) for v in st2.object_pos], st2.goal_dist, st2.success, st2.steps_left))
st = robo.state(0)
print("FINAL goal_dist=%.4f achieved=%s desired=%s success=%s terminated=%s truncated=%s left=%d" % (
    st.goal_dist, [round(v,4) for v in st.achieved_goal], [round(v,4) for v in st.desired_goal], st.success, st.terminated, st.truncated, st.steps_left))
print("robo.done", robo.done)