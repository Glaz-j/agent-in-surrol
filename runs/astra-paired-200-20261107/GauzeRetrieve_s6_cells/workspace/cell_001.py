s = robo.state()
print(s)
u = 0.01*s.world_scale
g = np.array(s.grasp_point)
goal = np.array(s.place_point)
# Plan: ~10 travel, 9 descend, 4 close, 9 lift, 3 translate, 3 goal steps.
print(robo.move_to((g + [0,0,2.5*u]).tolist(), gripper=1, step_clip=0.8*u, max_steps=13))