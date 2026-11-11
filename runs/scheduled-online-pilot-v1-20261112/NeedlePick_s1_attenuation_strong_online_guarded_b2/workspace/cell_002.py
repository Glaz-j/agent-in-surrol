s = robo.state()
target = np.array(s.tip_pos) + np.array(s.desired_goal) - np.array(s.achieved_goal)
if not s.terminated:
    print('Deliver held needle', robo.move_to(target.tolist(), gripper=-1, step_clip=0.02, max_steps=min(10,s.steps_left)))
print('Final state', robo.state())