s0 = robo.state(0)
s1 = robo.state(1)
print("task:", robo.task, "n_arms:", robo.n_arms, "world_scale:", robo.world_scale)
for name, s in (("arm0", s0), ("arm1", s1)):
    print("---", name, "---")
    for f in ("step","steps_left","tip_pos","tip_euler","jaw_opening","object_pos","object_yaw",
              "grasp_point","achieved_goal","desired_goal","goal_dist","holding","success",
              "terminated","truncated","place_point","arm","n_arms"):
        print(" ", f, "=", getattr(s, f))