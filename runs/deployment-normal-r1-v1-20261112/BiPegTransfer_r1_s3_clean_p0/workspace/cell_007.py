sp=robo.state(0); place=np.array(sp.place_point)
print(robo.move_to([place[0],place[1],sp.tip_pos[2]],-1,arm=0,step_clip=.035,max_steps=11))
print(robo.state(0))