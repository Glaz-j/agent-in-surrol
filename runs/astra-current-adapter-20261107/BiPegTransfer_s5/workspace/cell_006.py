a=robo.state(0); b=robo.state(1)
print('retreat',robo.move_to_both(list(a.tip_pos),-1,[b.tip_pos[0],b.tip_pos[1],3.725],1,step_clip=.05,max_steps=1))
a=robo.state(0); print(a)
place=a.place_point
print('deliver',robo.move_to([place[0],place[1],a.tip_pos[2]],-1,arm=0,step_clip=.05,max_steps=2))
print('release',robo.set_gripper(False,arm=0,steps=4))
print(robo.state(0))