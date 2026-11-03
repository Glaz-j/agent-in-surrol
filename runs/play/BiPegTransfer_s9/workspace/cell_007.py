import math
s0 = robo.state(0); s1 = robo.state(1)
u = 0.01 * robo.world_scale
B = list(s0.object_pos); D = list(s0.desired_goal)
dx, dy = D[0]-B[0], D[1]-B[1]
n = math.hypot(dx, dy); ux, uy = dx/n, dy/n
az = B[2] + 0.012
ax = B[0] - 0.030*ux
ay = max(B[1] - 0.030*uy, -0.012)
print("B", [round(v,4) for v in B], "D", [round(v,4) for v in D], "n", round(n,4))
print("approach", [round(ax,4), round(ay,4), round(az,4)],
      "grasp0", [round(v,4) for v in s0.grasp_point], "steps_left", s0.steps_left)
r = robo.move_to([ax, ay, az], gripper=1.0, arm=0, step_clip=1.0*u, max_steps=5, tol=0.004)
print("approach:", r.reached, round(r.final_dist,4), "steps", r.steps_used,
      "final", [round(v,4) for v in r.final_xyz], "left", robo.state(0).steps_left)
sl = robo.state(0).steps_left
if sl > 0:
    r2 = robo.move_to([D[0], D[1], az], gripper=1.0, arm=0, step_clip=1.0*u,
                      max_steps=min(2, sl), tol=0.003)
    print("sweep:", r2.reached, round(r2.final_dist,4), "steps", r2.steps_used,
          "left", robo.state(0).steps_left)
s0 = robo.state(0)
print("final: obj", [round(v,4) for v in s0.object_pos], "goal_dist", round(s0.goal_dist,4),
      "success", s0.success, "terminated", s0.terminated, "truncated", s0.truncated, "done", robo.done)