s=robo.state()
p=s.place_point
print('transport',robo.move_to([p[0],p[1],s.tip_pos[2]],gripper=-1,step_clip=0.8*0.01*s.world_scale,max_steps=13))
if not robo.done:
    print('release',robo.set_gripper(False,steps=min(6,robo.state().steps_left)))
print(robo.state())