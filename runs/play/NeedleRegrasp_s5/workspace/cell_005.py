u=0.05
def S(): return robo.state(0), robo.state(1)
s0, s1 = S()
L = s1.achieved_goal
print('BEFORE link1', [round(v,4) for v in L], 'grasp1', [round(v,4) for v in s1.grasp_point], 'tip1', [round(v,4) for v in s1.tip_pos], 'left', s1.steps_left, 'holding0', s0.holding)
cands = [(L[0], L[1], L[2]), (L[0]+0.004, L[1], L[2]), (L[0]+0.004, L[1]-0.012, L[2])]
ok=False
for i,(tx,ty,tz) in enumerate(cands):
    r = robo.move_to([tx,ty,tz], gripper=1.0, arm=1, step_clip=0.02, max_steps=3, tol=0.0015)
    gr = robo.set_gripper(True, arm=1, steps=3)
    s1 = robo.state(1)
    print('try',i,(round(tx,4),round(ty,4),round(tz,4)),'moved',r.reached,round(r.final_dist,4),'jaw',round(gr.jaw_opening_start,3),'->',round(gr.jaw_opening_final,3),'blk',gr.jaws_blocked,'link1',[round(v,4) for v in s1.achieved_goal],'left',s1.steps_left)
    if gr.jaw_opening_final > 0.06:
        ok=True; break
print('GRIP', ok)
if ok:
    s0 = robo.state(0); t0 = s0.tip_pos
    r = robo.move_to([t0[0]-0.14, t0[1], t0[2]], gripper=1.0, arm=0, step_clip=0.05, max_steps=3, tol=0.003)
    print('psm1 retreat', r.reached, [round(v,4) for v in r.final_xyz], 'left', robo.state(0).steps_left)
    s1 = robo.state(1); t1 = s1.tip_pos
    r = robo.move_to([t1[0], t1[1], t1[2]+0.05], gripper=-1.0, arm=1, step_clip=0.02, max_steps=4, tol=0.003)
    s0,s1 = S()
    print('lift', r.reached, 'holding1', s1.holding, 'link1', [round(v,4) for v in s1.achieved_goal], 'gd', round(s1.goal_dist,4), 'left', s1.steps_left)