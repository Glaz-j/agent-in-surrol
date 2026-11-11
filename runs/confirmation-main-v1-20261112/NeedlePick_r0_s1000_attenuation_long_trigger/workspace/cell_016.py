s = robo.state()
print('Final native outcome:', 'success' if s.success else 'not successful', 'steps:', s.step, 'holding:', s.holding, 'goal distance:', s.goal_dist)
print(s)