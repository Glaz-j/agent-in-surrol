s0 = robo.state(0); s1 = robo.state(1)
print("task", robo.task, "n_arms", robo.n_arms, "ws", robo.world_scale, "done", robo.done)
for s in (s0, s1):
    print("--- arm", s.arm)
    for k in ("step","steps_left","tip_pos","tip_euler","jaw_opening","object_pos","object_yaw",
              "grasp_point","achieved_goal","desired_goal","place_point","goal_dist","holding"):
        print(" ", k, getattr(s, k))
u = 0.01 * robo.world_scale
print("u =", u)