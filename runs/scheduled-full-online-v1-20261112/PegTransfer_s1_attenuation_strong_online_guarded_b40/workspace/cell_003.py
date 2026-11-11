s=robo.state()
carry_z = 3.713
print('lift', robo.move_to([s.tip_pos[0],s.tip_pos[1],carry_z],gripper=-1,step_clip=0.035,max_steps=6))
print(robo.state())