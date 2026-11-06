r1=np.array(robo.state(1).tip_pos); r1[2]=3.725
print(robo.move_to(r1.tolist(),1,arm=1,step_clip=.05,max_steps=3))
s=robo.state(0); dest=np.array(s.place_point); dest[2]=s.tip_pos[2]
print(robo.move_to(dest.tolist(),-1,arm=0,step_clip=.035,max_steps=5))
print(robo.state(0))