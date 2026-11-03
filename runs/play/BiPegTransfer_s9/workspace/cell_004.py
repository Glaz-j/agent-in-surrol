s0, s1 = robo.state(0), robo.state(1)
u = 0.01 * robo.world_scale
t = [s1.grasp_point[0], -0.005, s1.grasp_point[2]]
r = robo.move_to(t, gripper=-1.0, arm=1, step_clip=0.7*u, max_steps=4, tol=0.0015)
print("P5 carry:", r.reached, "dist", round(r.final_dist,4), "steps", r.steps_used)
s0, s1 = robo.state(0), robo.state(1)
g0 = s0.grasp_point
print("after carry: holding1", s1.holding, "jaw1", round(s1.jaw_opening,3),
      "obj", [round(v,4) for v in s1.object_pos],
      "| grasp0", [round(v,4) for v in g0],
      "| grasp1", [round(v,4) for v in s1.grasp_point], "| steps_left", s0.steps_left)
lat = [g0[0], g0[1], 3.715]
r2 = robo.move_to(lat, gripper=1.0, arm=0, target_yaw=s0.object_yaw, step_clip=1.0*u, max_steps=4, tol=0.002)
print("P6 lateral:", r2.reached, "dist", round(r2.final_dist,4), "steps", r2.steps_used,
      "yaw_ok", r2.angle_reached, "final", [round(v,4) for v in r2.final_xyz])
s0 = robo.state(0)
print("tip0", [round(v,4) for v in s0.tip_pos], "yaw0", round(s0.tip_euler[2],3), "steps_left", s0.steps_left)