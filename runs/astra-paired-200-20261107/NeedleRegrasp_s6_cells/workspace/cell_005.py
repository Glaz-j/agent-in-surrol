s=robo.state(1); target=np.array(s.place_point); high=target.copy(); high[2]=s.tip_pos[2]
print(robo.move_to(high.tolist(),-1,arm=1,step_clip=.025,max_steps=10))
print(robo.state(1))