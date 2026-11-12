live = robo.state(0)
grab0 = np.array(live.grasp_point)
print(robo.move_to([grab0[0], grab0[1], 3.725], 1, arm=0, target_yaw=live.object_yaw + math.pi, step_clip=min(0.01 * robo.world_scale, 0.05 * 1.3), max_steps=3))
print(robo.move_to(grab0.tolist(), 1, arm=0, step_clip=min(0.01 * robo.world_scale, 0.02 * 1.3), max_steps=3))