p=np.array(robo.state(1).place_point)
print(robo.move_to(p.tolist(),-1,arm=1,step_clip=.5*u,max_steps=14))
print(robo.state(1))