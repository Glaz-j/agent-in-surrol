s = robo.state()
g = np.array(s.grasp_point)
u = 0.01*s.world_scale
goal = np.array(s.place_point)
print(robo.set_gripper(True, steps=4))
print(robo.move_to((g + [0,0,3.5*u]).tolist(), gripper=-1, max_steps=12))
print(robo.state())