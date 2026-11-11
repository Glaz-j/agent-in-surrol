s=robo.state(0)
source=np.array(s.grasp_point)
carry_z=source[2]+0.15
print('close arm0',robo.set_gripper(True,arm=0,steps=3))
print('lift arm0',robo.move_to([source[0],source[1],carry_z],-1,arm=0,step_clip=.03,max_steps=6))
print(robo.state(0))