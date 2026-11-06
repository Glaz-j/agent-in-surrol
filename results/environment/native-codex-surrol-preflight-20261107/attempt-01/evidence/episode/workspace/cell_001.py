state = robo.state()
print(robo.task, state)
unit = 0.01 * state.world_scale
goal = np.array(state.desired_goal)
hover = goal + np.array([0.0, 0.0, 1.5 * unit])
result = robo.move_to(hover.tolist(), gripper=1.0, step_clip=unit, max_steps=15)
print('Hover:', result)
if result.reached and not result.terminated and not result.truncated:
    result = robo.move_to(goal.tolist(), gripper=1.0, step_clip=0.4 * unit, max_steps=12)
    print('Goal:', result)
print('Final:', robo.state())