def phase(name, fn):
    if robo.state().terminated or robo.state().truncated: return None
    r=fn(); print(name,r); return r
s0=robo.state(0); s1=robo.state(1)
p1=np.array(s1.tip_pos); p1[1]+=0.0355
phase('carry to handoff',lambda:robo.move_to(p1.tolist(),-1,arm=1,step_clip=0.035,max_steps=3))
s0=robo.state(0); q=np.array(s0.grasp_point); h=q.copy(); h[2]=3.72
phase('receiver hover correction',lambda:robo.move_to(h.tolist(),1,arm=0,step_clip=0.05,max_steps=3))
q=np.array(robo.state(0).grasp_point)
phase('receiver descend',lambda:robo.move_to(q.tolist(),1,arm=0,step_clip=0.02,max_steps=3))
phase('receiver close',lambda:robo.set_gripper(True,arm=0,steps=3))
phase('giver open',lambda:robo.set_gripper(False,arm=1,steps=2))
p1=np.array(robo.state(1).tip_pos); p1[2]=3.725
phase('giver retreat upward',lambda:robo.move_to(p1.tolist(),1,arm=1,step_clip=0.035,max_steps=3))
print('handoff states',robo.state(0),robo.state(1))
if robo.state(0).holding and not robo.done:
    s=robo.state(0)
    target=np.array(s.tip_pos)
    target[:2]+=np.array(s.desired_goal)[:2]-np.array(s.object_pos)[:2]
    phase('deliver',lambda:robo.move_to(target.tolist(),-1,arm=0,step_clip=0.035,max_steps=min(11,robo.state().steps_left)))
    if not robo.done and robo.state().steps_left:
        phase('release and settle',lambda:robo.set_gripper(False,arm=0,steps=min(6,robo.state().steps_left)))
print('final state',robo.state(0))