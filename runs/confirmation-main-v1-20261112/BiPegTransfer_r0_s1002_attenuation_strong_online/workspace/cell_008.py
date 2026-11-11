s=robo.state(1); target=np.array(s.tip_pos)+np.array(s.desired_goal)-np.array(s.object_pos)
print(robo.move_to(target,-1,arm=1,step_clip=.05,max_steps=3))
if not robo.done: print(robo.set_gripper(False,arm=1,steps=1))
print(robo.state(1))