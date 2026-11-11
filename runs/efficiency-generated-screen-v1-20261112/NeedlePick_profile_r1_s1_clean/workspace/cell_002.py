final_state = robo.state()
tip_travel = 0.0
for k in range(1, final_state.step + 1):
    previous_tip = robo.state(step=k - 1).tip_pos
    current_tip = robo.state(step=k).tip_pos
    tip_travel += math.dist(previous_tip, current_tip)
print('Native success:', final_state.success,
      'simulator steps:', final_state.step,
      'tip travel (world units):', tip_travel,
      'goal distance:', final_state.goal_dist,
      'steps remaining:', final_state.steps_left)
if not final_state.success:
    print('Not a speedup: native successful completion was not observed.')