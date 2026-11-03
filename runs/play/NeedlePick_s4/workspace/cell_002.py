u = 0.01 * robo.state().world_scale
s = robo.state()
g = s.grasp_point
hover = [g[0], g[1], g[2] + 2.5*u]
m = robo.move_to(hover, 1.0, target_yaw=s.object_yaw, step_clip=1.0*u)
print("hover", m.reached, m.final_dist, m.steps_used, m.final_angle, m.angle_reached)
st = robo.state()
print("tip", st.tip_pos, "yaw", st.tip_euler[2], "steps_left", st.steps_left)