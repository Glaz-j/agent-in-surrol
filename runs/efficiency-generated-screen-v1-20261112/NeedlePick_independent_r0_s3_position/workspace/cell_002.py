needle_pick_policy()
final_state = robo.state()
print('Native success:', final_state.success,
      'steps:', final_state.step,
      'steps left:', final_state.steps_left,
      'goal distance:', final_state.goal_dist,
      'holding:', final_state.holding)
