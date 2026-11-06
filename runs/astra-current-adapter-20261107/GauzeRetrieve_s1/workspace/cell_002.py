print('close',robo.set_gripper(True,steps=4))
print('lift',robo.move_to([g[0],g[1],high],gripper=-1,max_steps=12))
print(robo.state())