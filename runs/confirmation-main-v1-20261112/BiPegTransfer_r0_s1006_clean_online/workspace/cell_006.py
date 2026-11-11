p1=np.array(robo.state(1).tip_pos);p1[2]=3.725
print(robo.move_to(p1,1,arm=1,step_clip=u,max_steps=2))
p=robo.state(0).place_point
print(robo.move_to([p[0],p[1],3.6902],-1,arm=0,step_clip=.7*u,max_steps=8))
print(robo.state(0))