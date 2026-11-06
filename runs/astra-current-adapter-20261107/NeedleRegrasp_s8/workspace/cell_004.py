ret=np.array(robo.state(0).tip_pos); ret[0]-=.15
print(robo.move_to(ret.tolist(),1,arm=0,step_clip=.05,max_steps=5))
s=robo.state(1); target=np.array(s.tip_pos)+np.array(s.desired_goal)-np.array(s.achieved_goal)
print('delivery target',target,'holding',s.holding)
print(robo.move_to(target.tolist(),-1,arm=1,step_clip=.025,max_steps=14));print(robo.state(1))