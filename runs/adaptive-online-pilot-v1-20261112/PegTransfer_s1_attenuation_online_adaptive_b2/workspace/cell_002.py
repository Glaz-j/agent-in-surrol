s = robo.state()
p = s.place_point
print('carry', robo.move_to([p[0],p[1],s.tip_pos[2]], gripper=-1,step_clip=0.04,max_steps=14))
if not robo.done:
    print('release',robo.set_gripper(False,steps=min(6,robo.state().steps_left)))
print('final',robo.state())