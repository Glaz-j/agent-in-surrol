current = robo.state()
print('Live state:', current)
unit = 0.01 * current.world_scale
pickup = np.array(current.grasp_point, dtype=float)
transport_z = float(pickup[2] + 3.5 * unit)