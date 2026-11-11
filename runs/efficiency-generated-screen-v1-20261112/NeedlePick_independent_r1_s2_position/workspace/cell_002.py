print('NeedlePick: short aligned approach, vertical clearance, live goal correction.')
for attempt in range(2):
    if not active():
        break
    if not robo.state().holding:
        print('Grasp attempt:', attempt + 1)
        grasp_once()
    if not active():
        break
    if robo.state().holding:
        deliver()
    if not active():
        break

final_state = robo.state()
print('Native success:', final_state.success,
      'steps:', final_state.step,
      'steps left:', final_state.steps_left,
      'holding:', final_state.holding,
      'goal distance:', final_state.goal_dist)
