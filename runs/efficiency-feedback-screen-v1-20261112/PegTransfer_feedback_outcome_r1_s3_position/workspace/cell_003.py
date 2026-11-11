final_state = robo.state()
tip_history = [robo.state(step=k).tip_pos for k in range(initial_state.step, final_state.step + 1)]
tip_travel = sum([distance(tip_history[k - 1], tip_history[k]) for k in range(1, len(tip_history))])
actions_used = final_state.step - initial_state.step
print('Native success:', final_state.success, 'actions:', actions_used,
      'tip travel (world units):', tip_travel, 'steps remaining:', final_state.steps_left)
if final_state.success:
    print('Successful-completion efficiency:', actions_used, tip_travel)
else:
    print('Not a speedup: native task success was not reached; goal distance:', final_state.goal_dist)