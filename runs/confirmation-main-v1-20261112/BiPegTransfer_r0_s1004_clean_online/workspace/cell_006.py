p=robo.state(0).place_point
r=robo.state(1).tip_pos
print(robo.move_to_both([p[0],p[1],3.69032],-1,[r[0],r[1],3.725],1,step_clip=.035,max_steps=8))
print(robo.state(0))