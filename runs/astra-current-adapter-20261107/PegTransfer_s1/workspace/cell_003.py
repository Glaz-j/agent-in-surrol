s=robo.state(); p=s.place_point
print('transport',robo.move_to([p[0],p[1],high],gripper=-1,step_clip=u,max_steps=10))
print('arrival',robo.state())
if not robo.done:
 print('release',robo.set_gripper(False,steps=min(6,robo.state().steps_left)))
print('final',robo.state())