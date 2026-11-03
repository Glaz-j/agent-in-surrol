s = robo.state()
u = 0.01 * s.world_scale
print("STEP0: step", s.step, "left", s.steps_left, "scale", s.world_scale, "jaw", round(s.jaw_opening,4))
print("tip", s.tip_pos, "euler", s.tip_euler)
print("obj", s.object_pos, "yaw", s.object_yaw)
print("grasp", s.grasp_point)
print("ach", s.achieved_goal)
print("des", s.desired_goal, "place", s.place_point, "gd", round(s.goal_dist,5))

g = list(s.grasp_point)
d = list(s.place_point if s.place_point is not None else s.desired_goal)

def mv(target, grip, clip, maxs=15, tol=None):
    if robo.done:
        print("  (done, skip)"); return None
    kw = dict(gripper=grip, step_clip=clip, max_steps=maxs)
    if tol is not None:
        kw['tol'] = tol
    try:
        r = robo.move_to([float(x) for x in target], **kw)
    except BaseException as e:
        print("  MOVE-EXC", type(e).__name__, e); return None
    print("  mv", [round(x,4) for x in target], "reached", r.reached, "resid", round(r.final_dist,4),
          "steps", r.steps_used, "step", robo.state().step, "done", robo.done)
    return r

# ---- grasp sequence: hover (and open), slow descent, close, lift ----
mv([g[0], g[1], g[2] + 2.5*u], 1.0, 1.0*u, 15)
mv([g[0], g[1], g[2]], 1.0, 0.4*u, 12)
if not robo.done:
    gr = robo.set_gripper(True, steps=4)
    print("  close: jaw", round(gr.jaw_opening_final,3), "blocked", gr.jaws_blocked,
          "constraint", gr.grasp_constraint, "steps", gr.steps_used)
mv([g[0], g[1], g[2] + 3.5*u], -1.0, 0.6*u, 12)
st = robo.state()
print("afterLift: holding", st.holding, "step", st.step, "left", st.steps_left,
      "obj", st.object_pos, "ach", st.achieved_goal, "gd", round(st.goal_dist,4))

# ---- transport to place point (goal is in the air -> keep holding) ----
if st.holding and not robo.done:
    mv([d[0], d[1], st.tip_pos[2]], -1.0, 0.7*u, 15)
    st2 = robo.state()
    err = [d[i] - st2.achieved_goal[i] for i in range(3)]
    norm = math.sqrt(sum(e*e for e in err))
    if norm > 0.2:
        print("  corr too large, aiming directly at d")
        tgt = list(d)
    else:
        tgt = [st2.tip_pos[i] + err[i] for i in range(3)]
    print("  err", [round(e,4) for e in err], "|err|", round(norm,4), "tgt", [round(t,4) for t in tgt])
    mv(tgt, -1.0, 0.5*u, 15)
    st3 = robo.state()
    print("FINAL: gd", round(st3.goal_dist,5), "success", st3.success, "holding", st3.holding, "step", st3.step)
elif not robo.done:
    print("GRASP FAILED - holding False after lift")