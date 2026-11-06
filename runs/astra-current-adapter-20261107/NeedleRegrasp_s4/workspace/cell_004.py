ret=np.array(robo.state(0).tip_pos); ret[0]-=.10
print(robo.move_to(ret.tolist(),1,arm=0,step_clip=.025,max_steps=6)); print(robo.state(1))
if not robo.done:
    dest=robo.state(1).place_point
    print(robo.move_to(dest,-1,arm=1,step_clip=.025,max_steps=12)); print(robo.state(1))