s0 = robo.state(0)
s1 = robo.state(1)
print("task:", robo.task, "scale:", robo.world_scale, "n_arms:", robo.n_arms)
for s in (s0, s1):
    print("--- arm", s.arm)
    for f in ("step","steps_left","tip_pos","tip_euler","jaw_opening","object_pos","object_yaw","grasp_point","achieved_goal","desired_goal","place_point","goal_dist","holding","success","terminated","truncated"):
        print(" ", f, "=", getattr(s, f))