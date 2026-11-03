carry1 = [g1[0], -0.015, g1[2] + 3.0*u]
m3 = robo.move_to(carry1, -1.0, arm=1, step_clip=1.0*u, max_steps=9)
print("carry reached", m3.reached, "dist", round(m3.final_dist,4), "final", tuple(round(v,4) for v in m3.final_xyz), "steps", m3.steps_used)
s1c = robo.state(1); s0c = robo.state(0)
print("arm1 holding", s1c.holding, "tip", tuple(round(v,4) for v in s1c.tip_pos))
print("arm0 grasp_point", tuple(round(v,4) for v in s0c.grasp_point), "yaw0_obj", round(s0c.object_yaw,4))
print("arm0 tip", tuple(round(v,4) for v in s0c.tip_pos), "euler", tuple(round(v,4) for v in s0c.tip_euler))
print("step", s0c.step, "left", s0c.steps_left)
print("desired", s0c.desired_goal, "place", s0c.place_point)