ret=np.array(robo.state(0).tip_pos);ret[0]-= .15
print(robo.move_to(ret.tolist(),1,arm=0,step_clip=.5*u,max_steps=8))
print(robo.state(1))
if not robo.done:
    print(robo.move_to(robo.state(1).place_point,-1,arm=1,step_clip=.5*u,max_steps=12))
print(robo.state(1))