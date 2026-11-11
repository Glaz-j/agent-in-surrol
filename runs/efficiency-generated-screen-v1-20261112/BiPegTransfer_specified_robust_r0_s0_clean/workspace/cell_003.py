transfer()
final_state = robo.state()
print('native_success', final_state.success,
      'steps', final_state.step,
      'steps_left', final_state.steps_left,
      'goal_dist', final_state.goal_dist)
