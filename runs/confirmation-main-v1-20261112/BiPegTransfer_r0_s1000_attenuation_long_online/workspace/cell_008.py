p0=np.array(robo.state(0).tip_pos); p1=np.array(robo.state(1).tip_pos); p1[2]=3.725
print(robo.move_to_both(p0,-1,p1,1,step_clip=u,max_steps=1))
print(robo.state(0))