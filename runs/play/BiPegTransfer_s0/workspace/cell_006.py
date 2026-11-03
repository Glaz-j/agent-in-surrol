import math
u=0.01*robo.world_scale
def neq(cur,t): return t+math.pi*round((cur-t)/math.pi)
out=[]
try:
    # ---- carry: arm1 hauls bar to handoff, arm0 pre-positions (yaw aligned)
    s0=robo.state(0); s1=robo.state(1)
    g0=list(s0.grasp_point); g1=list(s1.grasp_point)
    d=[g0[i]-g1[i] for i in range(3)]
    pl=list(s0.place_point)
    Yh=0.0
    psm2=[pl[0]-d[0], Yh-d[1], g1[2]]
    aim0=[pl[0], Yh, g1[2]+d[2]+0.02]
    yaw0=neq(s0.tip_euler[2], s0.object_yaw)
    r=robo.move_to_both(aim0, -1.0, psm2, -1.0, target_angle0=yaw0, step_clip=1.0*u, tol=0.03, max_steps=6)
    out.append(('carry', r.first.reached, r.first.steps_used, round(r.first.final_dist,4), r.first.angle_reached,
                r.second.reached, r.second.steps_used, round(r.second.final_dist,4), robo.state().steps_left))

    # ---- arm0 final descent onto live grasp point
    s0=robo.state(0); g0=list(s0.grasp_point)
    yaw0=neq(s0.tip_euler[2], s0.object_yaw)
    r=robo.move_to(g0, 1.0, arm=0, target_yaw=yaw0, step_clip=0.6*u, tol=0.0015, max_steps=2)
    out.append(('appr0', r.reached, r.steps_used, round(r.final_dist,4), r.angle_reached, robo.state().steps_left))

    gr=robo.set_gripper(True, arm=0, steps=2)
    out.append(('close0', round(gr.jaw_opening_final,3), gr.jaws_blocked, gr.steps_used, robo.state().steps_left))

    # ---- psm2 opens and lifts clear
    s1=robo.state(1)
    r=robo.move_to([s1.tip_pos[0], s1.tip_pos[1], s1.tip_pos[2]+0.04], 1.0, arm=1, step_clip=1.0*u, tol=0.01, max_steps=1)
    out.append(('retreat1', r.reached, r.steps_used, 'h0', robo.state(0).holding, 'h1', robo.state(1).holding, robo.state().steps_left))

    # ---- final carry on arm0, release at transport height over place point
    s0=robo.state(0); g0=list(s0.grasp_point); pl=list(s0.place_point)
    r=robo.move_to([pl[0], pl[1], g0[2]], -1.0, arm=0, step_clip=1.0*u, tol=0.01, max_steps=2)
    out.append(('final', r.reached, r.steps_used, round(r.final_dist,4), robo.state().steps_left))
    gr=robo.set_gripper(False, arm=0, steps=1)
    out.append(('release', gr.steps_used, round(robo.state().goal_dist,4), robo.state().steps_left, robo.state().terminated))
except BaseException as e:
    out.append(('STOP', type(e).__name__, str(e)))
for o in out: print(o)
print('done', robo.done, 'gd', round(robo.state().goal_dist,4), 'left', robo.state().steps_left)