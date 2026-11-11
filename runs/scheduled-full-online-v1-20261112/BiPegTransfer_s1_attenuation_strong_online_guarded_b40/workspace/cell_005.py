s=robo.state(0)
p=s.place_point
print(robo.move_to_both([p[0],p[1],s.tip_pos[2]],-1,[2.60,-0.15,3.725],1,step_clip=0.04,max_steps=8))
print(robo.state(0))