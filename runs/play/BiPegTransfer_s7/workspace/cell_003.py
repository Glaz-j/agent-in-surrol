st = robo.state(0)
def delta_of(s):
    return [s.grasp_point[i] - s.tip_pos[i] for i in range(3)]
print("pre-transport tip", [round(v,4) for v in st.tip_pos], "grasp", [round(v,4) for v in st.grasp_point], "place", [round(v,4) for v in place], "holding", st.holding)
d = delta_of(st)
tgt = [place[0] - d[0], place[1] - d[1], st.tip_pos[2]]
print("transport target", [round(v,4) for v in tgt])
mv4 = robo.move_to(tgt, -1.0, arm=0, step_clip=0.8*u, max_steps=9)
st = robo.state(0)
print("TRANSPORT reached=%s dist=%.4f used=%d holding=%s step=%d left=%d" % (mv4.reached, mv4.final_dist, mv4.steps_used, st.holding, st.step, st.steps_left))
print("  tip", [round(v,4) for v in st.tip_pos], "grasp", [round(v,4) for v in st.grasp_point], "obj", [round(v,4) for v in st.object_pos])
ex = place[0] - st.grasp_point[0]; ey = place[1] - st.grasp_point[1]
print("  xy err", round(ex,4), round(ey,4))
if max(abs(ex), abs(ey)) > 0.004:
    tgt2 = [st.tip_pos[0] + ex, st.tip_pos[1] + ey, st.tip_pos[2]]
    mv5 = robo.move_to(tgt2, -1.0, arm=0, step_clip=0.3*u, max_steps=6)
    st = robo.state(0)
    print("CORRECT reached=%s dist=%.4f used=%d step=%d left=%d" % (mv5.reached, mv5.final_dist, mv5.steps_used, st.step, st.steps_left))
    print("  tip", [round(v,4) for v in st.tip_pos], "grasp", [round(v,4) for v in st.grasp_point])
print("release height", round(st.tip_pos[2],4), "place z", round(place[2],4))
try:
    gr = robo.set_gripper(False, arm=0, steps=6)
    print("RELEASE final_open=%.4f steps=%d" % (gr.jaw_opening_final, gr.steps_used))
except BaseException as e:
    print("EpisodeFinished during release:", type(e).__name__)
st = robo.state(0)
print("AFTER step=%d left=%d goal_dist=%.4f achieved=%s desired=%s success=%s terminated=%s" % (
    st.step, st.steps_left, st.goal_dist, [round(v,4) for v in st.achieved_goal], [round(v,4) for v in st.desired_goal], st.success, st.terminated))