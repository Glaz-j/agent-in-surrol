final_snapshot = robo.state()
if final_snapshot.success:
    tip_distance = 0.0
    previous_tip = initial_snapshot.tip_pos
    for observation_step in range(initial_snapshot.step + 1, final_snapshot.step + 1):
        measured_tip = robo.state(step=observation_step).tip_pos
        tip_distance += math.dist(previous_tip, measured_tip)
        previous_tip = measured_tip
    print({'native_success': True,
           'simulator_actions': final_snapshot.step - initial_snapshot.step,
           'tip_travel_world_units': tip_distance,
           'steps_left': final_snapshot.steps_left})
else:
    print({'native_success': False, 'steps_used': final_snapshot.step,
           'steps_left': final_snapshot.steps_left,
           'goal_dist': final_snapshot.goal_dist,
           'efficiency_result': 'Not a successful-completion speedup'})