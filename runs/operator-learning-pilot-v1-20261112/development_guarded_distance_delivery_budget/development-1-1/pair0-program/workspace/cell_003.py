p = robo.state().place_point
print(robo.move_to([p[0], p[1], high], gripper=-1, step_clip=0.8 * u, max_steps=max(1, min(40, robo.state().steps_left - 4, max(9, int(math.ceil(np.linalg.norm(np.asarray([p[0], p[1], high]) - np.asarray(robo.state().tip_pos)) / (0.8 * u))) + 2))) if robo.n_arms == 1 and 0.8 * u is not None and (0.8 * u > 0) else 9))
if not robo.done:
    print(robo.set_gripper(False, steps=max(1, min(6, robo.state().steps_left)) if robo.n_arms == 1 and 6 > 1 else 6))
print(robo.state())