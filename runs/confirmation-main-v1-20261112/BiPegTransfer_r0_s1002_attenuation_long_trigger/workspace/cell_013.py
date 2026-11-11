s = robo.state(0)
r = robo.state(1)
if r.holding and (not s.terminated) and (not s.truncated):
    h = np.array(s.grasp_point)
    yaw = s.object_yaw
    yaw = yaw + round((s.tip_euler[2] - yaw) / math.pi) * math.pi
    print(robo.move_to([h[0], h[1], ceiling], 1, arm=0, target_yaw=yaw, step_clip=u, max_steps=min(3, s.steps_left)))