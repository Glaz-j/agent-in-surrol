s=robo.state()
p=s.place_point
print('Transport:',robo.move_to([p[0],p[1],s.tip_pos[2]],gripper=-1,step_clip=0.01*s.world_scale,tol=0.002,max_steps=7))
s=robo.state()
if not s.terminated and not s.truncated:
    print('Release and settle:',robo.set_gripper(False,steps=min(6,s.steps_left)))
print('Final:',robo.state())