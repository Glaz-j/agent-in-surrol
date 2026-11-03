import math
u = 0.01 * robo.world_scale
s0 = robo.state(0); s1 = robo.state(1)
g0 = list(s0.grasp_point); g1 = list(s1.grasp_point)
place = list(s0.place_point)
hz = 2.5 * u
hover0 = [g0[0], g0[1], g0[2] + hz]
hover1 = [g1[0], g1[1], g1[2] + hz]
ty0 = s0.object_yaw + math.pi
ty1 = s1.object_yaw
print("hover0", [round(v,4) for v in hover0], "hover1", [round(v,4) for v in hover1], "ty0", round(ty0,4), "ty1", round(ty1,4))
mv = robo.move_to_both(hover0, 1.0, hover1, 1.0,
                       target_angle0=ty0, target_angle1=ty1,
                       step_clip=1.0*u, max_steps=12)
print("HOVER a0 reached=%s dist=%.4f used=%d ang_err=%.3f ang_ok=%s" % (mv.first.reached, mv.first.final_dist, mv.first.steps_used, mv.first.angle_error, mv.first.angle_reached))
print("HOVER a1 reached=%s dist=%.4f ang_err=%.3f ang_ok=%s" % (mv.second.reached, mv.second.final_dist, mv.second.angle_error, mv.second.angle_reached))
st = robo.state(0)
print("  a0 tip", [round(v,4) for v in st.tip_pos], "yaw", round(st.tip_euler[2],4), "step", st.step, "left", st.steps_left)
print("  a1 tip", [round(v,4) for v in robo.state(1).tip_pos])

if mv.first.reached:
    mv2 = robo.move_to(g0, 1.0, arm=0, target_yaw=ty0, step_clip=0.4*u, max_steps=9)
    print("DESC reached=%s dist=%.4f used=%d ang_err=%.3f ang_ok=%s" % (mv2.reached, mv2.final_dist, mv2.steps_used, mv2.angle_error, mv2.angle_reached))
    st = robo.state(0)
    print("  a0 tip", [round(v,4) for v in st.tip_pos], "step", st.step, "left", st.steps_left)
    if mv2.reached:
        gr = robo.set_gripper(True, arm=0, steps=4)
        print("CLOSE final=%.4f blocked=%s constraint=%s" % (gr.jaw_opening_final, gr.jaws_blocked, gr.grasp_constraint))
        mv3 = robo.move_to([g0[0], g0[1], g0[2] + 3.0*u], -1.0, arm=0, step_clip=0.5*u, max_steps=9)
        st = robo.state(0)
        print("LIFT reached=%s dist=%.4f used=%d holding=%s" % (mv3.reached, mv3.final_dist, mv3.steps_used, st.holding))
        print("  tip", [round(v,4) for v in st.tip_pos], "grasp", [round(v,4) for v in (st.grasp_point or [0,0,0])], "obj", [round(v,4) for v in st.object_pos], "step", st.step, "left", st.steps_left)
else:
    print("arm0 hover failed - not descending")