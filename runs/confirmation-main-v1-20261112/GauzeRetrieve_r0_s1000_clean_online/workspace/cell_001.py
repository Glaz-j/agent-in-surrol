s = robo.state()
print(s)
u = 0.01*s.world_scale
g = np.array(s.grasp_point)
p = np.array(s.place_point)
# Plan: hover 10 steps, descend 9, close 4, lift 9, transport 3, goal 3.
print(robo.move_to(g + [0,0,2.5*u], gripper=1, step_clip=0.8*u, max_steps=13))