s=robo.state()
if not s.terminated and not s.truncated:
    target=np.array(s.tip_pos)+np.array(s.desired_goal)-np.array(s.achieved_goal)
    print('Align held needle to goal',robo.move_to(target.tolist(),gripper=-1,step_clip=0.02,max_steps=min(10,s.steps_left)))
print(robo.state())