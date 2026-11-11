s0 = robo.state(arm=0)
s1 = robo.state(arm=1)
if s1.holding and (not s0.terminated) and (not s0.truncated):
    handoff = np.array(s0.grasp_point)
    yaw = s0.object_yaw
    if abs(math.atan2(math.sin(yaw + math.pi - s0.tip_euler[2]), math.cos(yaw + math.pi - s0.tip_euler[2]))) < abs(math.atan2(math.sin(yaw - s0.tip_euler[2]), math.cos(yaw - s0.tip_euler[2]))):
        yaw = yaw + math.pi
    print(robo.move_to([handoff[0], handoff[1], ceiling], 1, arm=0, target_yaw=yaw, step_clip=u, max_steps=4))
print('Midline', robo.state(arm=0), robo.state(arm=1))