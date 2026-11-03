s = robo.state()
print("task:", robo.task)
print("n_arms:", robo.n_arms, "world_scale:", robo.world_scale)
for f in ["step","steps_left","tip_pos","tip_euler","jaw_opening","object_pos","object_yaw",
          "grasp_point","achieved_goal","desired_goal","goal_dist","holding","place_point",
          "success","terminated","truncated","arm","n_arms"]:
    print(f, "=", getattr(s, f))
print("done:", robo.done)
u = 0.01 * s.world_scale
print("u =", u, " default step_clip =", 0.4*u)