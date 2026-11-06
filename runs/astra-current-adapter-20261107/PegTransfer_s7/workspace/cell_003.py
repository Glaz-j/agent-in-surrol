ss=robo.state()
if ss.holding:
 p=ss.place_point
 r=robo.move_to([p[0],p[1],high],gripper=-1,step_clip=0.8*u,max_steps=10); print('transport',r)
 if r.reached and not robo.done:
  print('release',robo.set_gripper(False,steps=min(6,robo.state().steps_left)))
print(robo.state())