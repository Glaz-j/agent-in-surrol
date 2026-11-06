p0=np.array(robo.state(0).tip_pos); p1=np.array(robo.state(1).tip_pos)
print(robo.move_to_both(p0.tolist(),-1,[p1[0],p1[1],3.725],1,step_clip=.035,max_steps=3))
print(robo.state(0))