def do_move(xyz, grip, yaw_target=None, clip=None, tag=""):
    if robo.done:
        print(tag, "SKIP (done)")
        return None
    kw = {}
    if yaw_target is not None:
        kw["target_yaw"] = yaw_target
    if clip is not None:
        kw["step_clip"] = clip
    m = robo.move_to(list(xyz), grip, **kw)
    print("MOVE", tag, "| reached", m.reached, "| final_dist", round(m.final_dist, 4),
          "| steps", m.steps_used, "| ang", round(m.final_angle, 3),
          "| ang_err", round(m.angle_error, 3), "| ang_ok", m.angle_reached,
          "| done", m.terminated, "| trunc", m.truncated)
    return m

def do_grip(close, steps, tag=""):
    if robo.done:
        print(tag, "SKIP (done)")
        return None
    gr = robo.set_gripper(close, steps=steps)
    print("GRIP", tag, "| close", gr.close, "| jaw", round(gr.jaw_opening_start, 3), "->",
          round(gr.jaw_opening_final, 3), "| blocked", gr.jaws_blocked,
          "| constraint", gr.grasp_constraint, "| steps", gr.steps_used, "| done", gr.terminated)
    return gr

s = robo.state(0)
u = 0.01 * s.world_scale
g = list(s.grasp_point)
yaw = s.object_yaw
print("=== PLAN START | u", u, "| grasp", [round(v,4) for v in g], "| yaw", round(yaw,4), "| steps_left", s.steps_left)

hover = [g[0], g[1], g[2] + 2.5*u]
do_move(hover, 1.0, yaw_target=yaw, clip=1.0*u, tag="1_hover_turn")
do_move(g, 1.0, yaw_target=yaw, clip=0.4*u, tag="2_descend")
do_grip(True, 4, tag="3_close")

high = [g[0], g[1], g[2] + 3.5*u]
do_move(high, -1.0, clip=0.4*u, tag="4_lift")
st = robo.state(0)
print("=== after lift | holding", st.holding, "| jaw", round(st.jaw_opening,3), "| step", st.step, "| goal_dist", round(st.goal_dist,4), "| done", robo.done)

if st.holding or robo.done:
    place = list(robo.state(0).place_point)
    do_move([place[0], place[1], high[2]], -1.0, clip=0.8*u, tag="5_carry")
    do_move([place[0], place[1], place[2]], -1.0, clip=0.4*u, tag="6_place_descend")
    do_grip(False, 4, tag="7_release")
else:
    print("=== GRASP MISSED -> retry")
    do_grip(False, 2, tag="R1_reopen")
    do_move(hover, 1.0, yaw_target=yaw, clip=0.8*u, tag="R2_hover")
    do_move(g, 1.0, yaw_target=yaw, clip=0.4*u, tag="R3_descend")
    do_grip(True, 3, tag="R4_close")
    do_move([g[0], g[1], g[2] + 2.5*u], -1.0, clip=0.8*u, tag="R5_lift")
    st2 = robo.state(0)
    print("=== retry lift | holding", st2.holding, "| step", st2.step, "| done", robo.done)
    if st2.holding:
        place = list(st2.place_point)
        do_move([place[0], place[1], st2.tip_pos[2]], -1.0, clip=1.0*u, tag="R6_carry")
        do_grip(False, 3, tag="R7_release")

sf = robo.state(0)
print("=== FINAL | step", sf.step, "| steps_left", sf.steps_left, "| tip", [round(v,4) for v in sf.tip_pos])
print("=== FINAL | achievement", [round(v,4) for v in sf.achieved_goal], "| desired", [round(v,4) for v in sf.desired_goal])
print("=== FINAL | goal_dist", round(sf.goal_dist,4), "| holding", sf.holding, "| success", sf.success, "| terminated", sf.terminated, "| truncated", sf.truncated)
print("=== robo.done:", robo.done)