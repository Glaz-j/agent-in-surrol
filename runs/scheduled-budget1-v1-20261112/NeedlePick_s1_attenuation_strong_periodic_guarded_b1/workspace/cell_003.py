s = robo.state()
print('Checkpoint:', s)
u = 0.01 * s.world_scale
g = np.array(s.grasp_point, dtype=float)
high = float(g[2] + 3.5 * u)
def active():
    q = robo.state()
    return not (q.success or q.terminated or q.truncated) and q.steps_left > 0