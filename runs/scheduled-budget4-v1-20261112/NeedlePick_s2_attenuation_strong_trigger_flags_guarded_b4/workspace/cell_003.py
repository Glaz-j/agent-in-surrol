import numpy as np
s = robo.state()
print('Checkpoint:', s)
u = 0.01 * s.world_scale
pregrasp = np.array(s.grasp_point, dtype=float)
carry_z = float(pregrasp[2] + 3.5 * u)