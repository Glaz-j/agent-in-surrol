u = 0.01*robo.world_scale
s0 = robo.state(0)
print("block", [round(v,4) for v in s0.object_pos], "gp0", [round(v,4) for v in s0.grasp_point],
      "yaw0", round(s0.object_yaw,3), "goal_dist", round(s0.goal_dist,4))
r = robo.move_to(list(s0.grasp_point), 1.0, arm=0, target_yaw=s0.object_yaw, step_clip=1.0*u, max_steps=7)
print("arm0 reach:", r.reached, "dist", round(r.final_dist,4), "steps", r.steps_used,
      "final", [round(v,4) for v in r.final_xyz], "ang_ok", r.angle_reached, round(r.final_angle,3))
print("left", robo.state(0).steps_left)