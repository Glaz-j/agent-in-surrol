live = robo.state()
print('Checkpoint:', live)
unit = 0.01 * live.world_scale
pickup = np.array(live.grasp_point, dtype=float)
carry_z = float(pickup[2] + 3.5 * unit)