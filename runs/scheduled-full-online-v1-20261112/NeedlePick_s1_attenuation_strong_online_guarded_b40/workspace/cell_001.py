s = robo.state()
g = np.array(s.grasp_point)
u = 0.01*s.world_scale
goal = np.array(s.place_point)
# Budget: hover ~9, descend ~9, close 4, lift ~9, transport ~2.
print(robo.move_to((g+[0,0,2.5*u]).tolist(), gripper=1, target_yaw=s.object_yaw, step_clip=0.8*u, max_steps=13))