s0 = robo.state()
u = 0.01 * s0.world_scale
G = tuple(s0.grasp_point)
GOAL = tuple(s0.place_point if s0.place_point is not None else s0.desired_goal)
print("S0 step", s0.step, "left", s0.steps_left, "tip", s0.tip_pos, "G", G, "GOAL", GOAL, "yaw", s0.object_yaw, "jaw", s0.jaw_opening)

def show(tag):
    st = robo.state()
    print(tag, "step", st.step, "left", st.steps_left, "tip", tuple(round(v,4) for v in st.tip_pos), "holding", st.holding, "goal_dist", round(st.goal_dist,5))

def go(xyz, grip, clip, ms, arm=0, tag=""):
    m = robo.move_to(list(xyz), grip, arm=arm, step_clip=clip, max_steps=ms)
    st = robo.state(arm)
    print("MOVE", tag, "reached", m.reached, "fd", round(m.final_dist,4), "steps", m.steps_used, "| step", st.step, "left", st.steps_left, "tip", tuple(round(v,4) for v in st.tip_pos))
    return m

try:
    hover = (G[0], G[1], G[2] + 2.5*u)
    go(hover, 1.0, 1.0*u, 11, tag="hover")
    go(G, 1.0, 0.4*u, 9, tag="descend")
    gr = robo.set_gripper(True, steps=4)
    st = robo.state()
    print("GRIP jaw", round(gr.jaw_opening_start,3), "->", round(gr.jaw_opening_final,3), "blocked", gr.jaws_blocked, "constraint", gr.grasp_constraint, "steps", gr.steps_used, "| step", st.step, "left", st.steps_left)
except BaseException as e:
    print("EXC", type(e).__name__, str(e)[:300])
print("done", robo.done)