a=robo.state(0); b=robo.state(1)
print(robo.move_to_both(list(a.tip_pos),-1,[b.tip_pos[0],b.tip_pos[1],3.725],1,step_clip=.7*u,max_steps=2))
print(robo.state(0));print(robo.state(1))