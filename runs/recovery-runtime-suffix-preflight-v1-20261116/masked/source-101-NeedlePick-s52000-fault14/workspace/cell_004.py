print('Carry to goal', pl_move(goal.tolist(), gripper=-1, step_clip=0.4 * u, max_steps=6, continuation=(False, ())))
print(pl_observe())