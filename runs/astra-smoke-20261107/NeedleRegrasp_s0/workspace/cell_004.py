retreat=np.array(robo.state(0).tip_pos)+np.array([-.1,0,0])
print(robo.move_to(retreat.tolist(),1,arm=0,step_clip=.5*u,max_steps=6))
s=robo.state(1)
print(s)
if s.holding and not robo.done:
    target=np.array(s.tip_pos)+np.array(s.desired_goal)-np.array(s.achieved_goal)
    print(robo.move_to(target.tolist(),-1,arm=1,step_clip=.5*u,max_steps=12))
print(robo.state(1))