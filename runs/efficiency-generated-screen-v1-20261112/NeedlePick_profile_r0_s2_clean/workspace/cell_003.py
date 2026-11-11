final_observation = robo.state()
tip_travel = 0.0
previous_tip = initial_observation.tip_pos
for recorded_step in range(initial_observation.step + 1, final_observation.step + 1):
    measured_tip = robo.state(step=recorded_step).tip_pos
    tip_travel += math.dist(previous_tip, measured_tip)
    previous_tip = measured_tip
print('Native success:', final_observation.success,
      'simulator actions:', final_observation.step - initial_observation.step,
      'tip travel (world units):', tip_travel,
      'remaining actions:', final_observation.steps_left,
      'goal distance:', final_observation.goal_dist)
