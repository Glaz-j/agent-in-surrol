s=robo.state()
if s.holding:
 p=s.place_point
 r=robo.move_to([p[0],p[1],high],gripper=-1,step_clip=0.8*u,max_steps=10); print('transport',r)
 if r.reached and not robo.done:
  print('release and settle',robo.set_gripper(False,steps=6))
print(robo.state())