s = robo.state()
g = np.array(s.grasp_point)
u = 0.01*s.world_scale
high = g[2] + 3.5*u
place = np.array(s.place_point)
print('descend', robo.move_to(g.tolist(), gripper=1, step_clip=0.4*u, max_steps=9))
print('close', robo.set_gripper(True, steps=4))
print(robo.state())