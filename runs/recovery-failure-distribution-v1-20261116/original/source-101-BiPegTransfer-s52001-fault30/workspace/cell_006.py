ret=np.array(robo.state(1).tip_pos);ret[2]=3.725
print('donor retreat upward',robo.move_to(ret.tolist(),1,arm=1,step_clip=.04,max_steps=2))
s=robo.state(0); dest=np.array(s.place_point);dest[2]=s.tip_pos[2]
print('deliver',robo.move_to(dest.tolist(),-1,arm=0,step_clip=.035,max_steps=8))
print(robo.state(0))