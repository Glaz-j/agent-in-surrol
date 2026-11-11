s = robo.state()
g = np.array(s.grasp_point); u = .01*s.world_scale
print('Initial', s)
print('Hover', robo.move_to(g + [0,0,2.5*u], gripper=1, target_yaw=s.object_yaw, step_clip=.8*u, max_steps=14))
print('Descend', robo.move_to(g, gripper=1, target_yaw=s.object_yaw, step_clip=.3*u, max_steps=12))
print('Close', robo.set_gripper(True, steps=4))
print('Lift', robo.move_to(g + [0,0,3.5*u], gripper=-1, max_steps=12))
print('After lift', robo.state())