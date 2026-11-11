s=robo.state()
# The needle is already clear of the tray. Compensate the measured grasp offset.
target=np.array(s.tip_pos)+np.array(s.desired_goal)-np.array(s.achieved_goal)
print('Deliver held needle',robo.move_to(target.tolist(),gripper=-1,step_clip=0.035,max_steps=s.steps_left))
print(robo.state())