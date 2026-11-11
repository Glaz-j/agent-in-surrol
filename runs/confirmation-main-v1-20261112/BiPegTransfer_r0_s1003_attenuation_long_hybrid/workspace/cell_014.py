s0 = robo.state(0)
s1 = robo.state(1)
if s1.holding and (not s0.terminated) and (not s0.truncated):
    handoff = np.array(s0.grasp_point)
    yaw = s0.object_yaw
    yaw += round((s0.tip_euler[2] - yaw) / np.pi) * np.pi
    print(robo.move_to([handoff[0], handoff[1], ceiling], 1, arm=0, target_yaw=yaw, step_clip=u, max_steps=3))
print(robo.state(0))