s = robo.state()
g = np.array(s.grasp_point)
u = .01*s.world_scale
goal = np.array(s.place_point)
print(robo.move_to(g.tolist(), gripper=1, target_yaw=s.object_yaw, step_clip=.3*u, max_steps=12))