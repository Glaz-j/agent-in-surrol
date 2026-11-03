u = 0.01 * robo.world_scale
s0 = robo.state(0); s1 = robo.state(1)
gp0 = s0.grasp_point
tip1 = s1.tip_pos
dy = (0.01 - gp0[1])
tgt = [tip1[0], tip1[1] + dy, tip1[2]]
print("carry target", [round(v,4) for v in tgt], "dy", round(dy,4))
r = robo.move_to(tgt, -1.0, arm=1, step_clip=0.7*u, max_steps=9)
print("carry", r.reached, round(r.final_dist,4), r.steps_used)
s0 = robo.state(0); s1 = robo.state(1)
print("holding", s1.holding, "| obj", [round(v,4) for v in s1.object_pos])
print("gp0", [round(v,4) for v in s0.grasp_point], "| gp1", [round(v,4) for v in s1.grasp_point])
print("tip1", [round(v,4) for v in s1.tip_pos], "| tip0", [round(v,4) for v in s0.tip_pos], "yaw0", round(s0.tip_euler[2],3))
print("step", s0.step, "left", s0.steps_left)