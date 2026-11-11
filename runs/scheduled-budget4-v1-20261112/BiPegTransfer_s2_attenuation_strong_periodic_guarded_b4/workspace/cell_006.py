complete_transfer()
final_state = robo.state(0)
print('Final status:', 'success' if final_state.success else 'not successful', 'steps:', final_state.step, 'remaining:', final_state.steps_left, 'goal distance:', final_state.goal_dist)