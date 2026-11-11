s = robo.state()
g = np.array(s.grasp_point); u = 0.01*s.world_scale
place = np.array(s.place_point)
high = g[2]+3.5*u
# Budget: ~11 hover, 9 descent, 4 close, 9 lift, 8 carry, 6 release = 47.
yaw = s.object_yaw + math.pi
print(robo.move_to([g[0],g[1],g[2]+2.5*u], gripper=1, target_yaw=yaw, step_clip=u, max_steps=14))
print(robo.state())