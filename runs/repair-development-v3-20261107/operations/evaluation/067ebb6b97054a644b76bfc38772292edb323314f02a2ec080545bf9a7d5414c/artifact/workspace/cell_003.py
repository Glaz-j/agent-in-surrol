transfer_block()
final_state = robo.state(0)
print('Native outcome:', final_state.success,
      'steps:', final_state.step,
      'remaining:', final_state.steps_left,
      'goal distance:', final_state.goal_dist)
