import numpy as np
s = robo.state()
print('Checkpoint:', s)
u = 0.01 * s.world_scale
g = np.array(s.grasp_point)
high = g[2] + 3.0 * u
approach_ok = s.holding
if not s.terminated and (not s.truncated) and (not s.holding):
    approach = robo.move_to(g.tolist(), gripper=1.0, step_clip=0.6 * u, max_steps=min(9, s.steps_left))
    print('Approach:', approach)
    approach_ok = approach.reached