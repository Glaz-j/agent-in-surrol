s = robo.state()
g = s.grasp_point
m = robo.move_to([g[0], g[1], g[2]], 1.0, target_yaw=s.object_yaw, step_clip=0.4*u)
print("descend", m.reached, m.final_dist, m.steps_used, m.final_angle, m.angle_error, m.angle_reached)
st = robo.state()
print("tip", st.tip_pos, "yaw", st.tip_euler[2], "left", st.steps_left)