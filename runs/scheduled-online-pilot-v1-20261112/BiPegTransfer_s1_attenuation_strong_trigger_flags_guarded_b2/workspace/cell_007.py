complete_transfer()
final_state = robo.state()
print('Final status:', 'success' if final_state.success else 'truncated' if final_state.truncated else 'incomplete', final_state)