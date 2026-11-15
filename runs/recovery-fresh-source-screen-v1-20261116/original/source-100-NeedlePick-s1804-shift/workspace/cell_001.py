s = robo.state()
print(s)
u = .01*s.world_scale
g = np.array(s.grasp_point)
goal = np.array(s.place_point)
# Plan: ~6 hover, 9 descend, 4 close, 9 lift, 3 carry steps.
yaw = s.object_yaw
print(robo.move_to((g + [0,0,2.5*u]).tolist(), gripper=1, target_yaw=yaw, step_clip=.8*u, max_steps=10))